"""
Main translation endpoint.
Handles audio translation pipeline: ASR → Translation → TTS.
"""

import time
import uuid
import io
import gc
import logging
import base64
from typing import Optional
from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from fastapi.responses import StreamingResponse
from utils.language_mapper import iso_to_nllb, iso_to_cartesia
from services.service_manager import get_service_manager

logger = logging.getLogger(__name__)
router = APIRouter()

# Get service manager (services are pre-loaded at startup)
service_manager = get_service_manager()


def encode_header_text(text: str, max_length: int = 200) -> str:
    """
    Encode text for HTTP header using base64.
    HTTP headers must be latin-1 compatible, so we base64 encode Unicode text.
    
    Args:
        text: Text to encode
        max_length: Maximum length before truncation
    
    Returns:
        Base64 encoded string (ASCII-safe)
    """
    if len(text) <= max_length:
        truncated = text
    else:
        truncated = text[:max_length] + "..."
    
    return base64.b64encode(truncated.encode('utf-8')).decode('ascii')


async def stream_translation_pipeline_sse(
    audio_bytes: bytes,
    source_lang: str,
    target_lang: str,
    speaker_gender: str,
    request_id: str,
    service_manager
):
    """
    Stream the entire translation pipeline with progressive SSE events.
    
    Sends events in order:
    1. processing_start - Pipeline started
    2. transcription - ASR result (as soon as available)
    3. translation - Translation result (as soon as available)
    4. audio chunks - TTS audio stream
    5. done - Pipeline complete
    
    Args:
        audio_bytes: Input audio file bytes
        source_lang: Source language ISO code
        target_lang: Target language ISO code
        speaker_gender: Speaker gender for TTS
        request_id: Request ID for logging
        service_manager: Service manager instance
    
    Yields:
        SSE-formatted events with progressive updates
    """
    import json
    
    try:
        # Get services
        audio_processor = service_manager.get_audio_processor()
        asr_service = service_manager.get_asr_service()
        translation_service = service_manager.get_translation_service()
        tts_service = service_manager.get_tts_service()
        
        # Send processing start event
        start_event = {
            "status": "processing",
            "stage": "started",
            "request_id": request_id
        }
        yield f"event: processing_start\ndata: {json.dumps(start_event, ensure_ascii=False)}\n\n"
        
        # Audio preprocessing
        logger.info("pipeline_audio_preprocessing", extra={
            "request_id": request_id,
            "step": "audio_preprocessing"
        })
        
        from utils.config import get_config
        config = get_config()
        max_duration = config.get("audio.max_duration", 300)
        audio_processor.validate_audio(audio_bytes, max_duration=max_duration)
        audio_array = audio_processor.file_to_numpy(audio_bytes, target_sr=16000)
        
        # Free audio bytes
        del audio_bytes
        audio_bytes = None
        
        # Validate language mapping
        if not asr_service.is_language_supported(source_lang):
            raise ValueError(f"Source language '{source_lang}' not supported")
        
        source_lang_nllb = iso_to_nllb(source_lang)
        target_lang_nllb = iso_to_nllb(target_lang)
        
        # ASR Processing
        logger.info("pipeline_asr_start", extra={
            "request_id": request_id,
            "step": "asr"
        })
        
        asr_start = time.time()
        transcription_result = asr_service.transcribe(
            audio_array,
            language=source_lang,
            beam_size=config.get("asr.beam_size", 5),
            task="transcribe",
            condition_on_previous_text=False
        )
        asr_time = time.time() - asr_start
        
        transcription_text = transcription_result['text']
        detected_language = transcription_result.get('language')
        
        # Free audio array and result
        del audio_array
        audio_array = None
        del transcription_result
        transcription_result = None
        gc.collect()
        
        # Send transcription event
        transcription_event = {
            "transcription": transcription_text,
            "detected_language": detected_language,
            "source_language": source_lang,
            "processing_time_ms": asr_time * 1000
        }
        yield f"event: transcription\ndata: {json.dumps(transcription_event, ensure_ascii=False)}\n\n"
        
        logger.info("pipeline_asr_complete", extra={
            "request_id": request_id,
            "step": "asr",
            "processing_time_ms": asr_time * 1000
        })
        
        # Translation Processing
        logger.info("pipeline_translation_start", extra={
            "request_id": request_id,
            "step": "translation"
        })
        
        translation_start = time.time()
        translation_result = translation_service.translate(
            transcription_text,
            source_lang_nllb,
            target_lang_nllb
        )
        translation_time = time.time() - translation_start
        
        translated_text = translation_result[0]
        
        # Free translation result
        del translation_result
        translation_result = None
        
        # Send translation event
        translation_event = {
            "translation": translated_text,
            "source_language": source_lang,
            "target_language": target_lang,
            "speaker_gender": speaker_gender,
            "processing_time_ms": translation_time * 1000
        }
        yield f"event: translation\ndata: {json.dumps(translation_event, ensure_ascii=False)}\n\n"
        
        logger.info("pipeline_translation_complete", extra={
            "request_id": request_id,
            "step": "translation",
            "processing_time_ms": translation_time * 1000
        })
        
        # TTS Streaming
        logger.info("pipeline_tts_start", extra={
            "request_id": request_id,
            "step": "tts",
            "speaker_gender": speaker_gender
        })
        
        chunk_count = 0
        total_bytes = 0
        
        async for audio_chunk in tts_service.synthesize_stream(translated_text, target_lang, speaker_gender):
            chunk_count += 1
            total_bytes += len(audio_chunk)
            
            # Base64-encode the audio chunk
            b64_audio = base64.b64encode(audio_chunk).decode('utf-8')
            
            # Send as regular data event (no event type = default message)
            yield f"data: {b64_audio}\n\n"
        
        logger.info("pipeline_tts_complete", extra={
            "request_id": request_id,
            "step": "tts",
            "total_chunks": chunk_count,
            "total_audio_bytes": total_bytes
        })
        
        # Send done event
        done_event = {
            "status": "complete",
            "total_audio_chunks": chunk_count,
            "total_audio_bytes": total_bytes,
            "processing_times": {
                "asr_ms": asr_time * 1000,
                "translation_ms": translation_time * 1000
            }
        }
        yield f"event: done\ndata: {json.dumps(done_event)}\n\n"
        
        logger.info("pipeline_complete", extra={
            "request_id": request_id,
            "total_chunks": chunk_count
        })
        
    except Exception as e:
        logger.error("pipeline_error", extra={
            "request_id": request_id,
            "error_type": type(e).__name__,
            "error_message": str(e)
        }, exc_info=True)
        
        # Send error event
        error_event = {
            "status": "error",
            "error": str(e),
            "error_type": type(e).__name__
        }
        yield f"event: error\ndata: {json.dumps(error_event)}\n\n"


async def stream_cartesia_tts_sse(text: str, target_lang_iso: str, request_id: str,
                                   transcription_text: str = "", source_lang: str = "",
                                   asr_time_ms: float = 0, translation_time_ms: float = 0,
                                   speaker_gender: str = "female"):
    """
    Stream TTS audio from Cartesia SSE endpoint in proper SSE format with metadata.
    
    This function converts the raw audio stream to SSE format by:
    1. Sending metadata events (transcription, translation, processing times)
    2. Getting audio chunks from Cartesia
    3. Base64-encoding each chunk
    4. Wrapping in SSE format: "data: <base64>\n\n"
    
    Args:
        text: Translated text to convert to speech
        target_lang_iso: Target language ISO code
        request_id: Request ID for logging
        transcription_text: Original transcribed text
        source_lang: Source language ISO code
        asr_time_ms: ASR processing time in milliseconds
        translation_time_ms: Translation processing time in milliseconds
        speaker_gender: Speaker gender - "male" or "female" (default: "female")
    
    Yields:
        SSE-formatted text lines with metadata and base64-encoded audio chunks
    """
    import json
    tts_service = service_manager.get_tts_service()
    
    logger.info("tts_streaming_start", extra={
        "request_id": request_id,
        "step": "tts_streaming",
        "streaming_enabled": True,
        "target_lang_iso": target_lang_iso,
        "speaker_gender": speaker_gender,
        "format": "SSE"
    })
    
    # Send individual events for progressive SSE format
    
    # 0. Send processing_start event
    start_event = {
        "status": "processing",
        "stage": "started",
        "request_id": request_id
    }
    yield f"event: processing_start\ndata: {json.dumps(start_event)}\n\n"
    
    # 1. Send transcription event
    if transcription_text:
        transcription_event = {
            "transcription": transcription_text,
            "detected_language": source_lang,
            "source_language": source_lang,
            "processing_time_ms": asr_time_ms
        }
        yield f"event: transcription\ndata: {json.dumps(transcription_event, ensure_ascii=False)}\n\n"
    
    # 2. Send translation event
    translation_event = {
        "translation": text,
        "source_language": source_lang,
        "target_language": target_lang_iso,
        "speaker_gender": speaker_gender,
        "processing_time_ms": translation_time_ms
    }
    yield f"event: translation\ndata: {json.dumps(translation_event, ensure_ascii=False)}\n\n"
    
    chunk_count = 0
    total_bytes = 0
    
    try:
        # Stream audio chunks from Cartesia and convert to SSE format
        async for audio_chunk in tts_service.synthesize_stream(text, target_lang_iso, speaker_gender):
            chunk_count += 1
            total_bytes += len(audio_chunk)
            
            # Base64-encode the audio chunk
            b64_audio = base64.b64encode(audio_chunk).decode('utf-8')
            
            # Wrap in SSE format
            sse_data = f"data: {b64_audio}\n\n"
            
            logger.debug("tts_sse_chunk_sent", extra={
                "request_id": request_id,
                "chunk_index": chunk_count,
                "chunk_size_bytes": len(audio_chunk),
                "b64_size_chars": len(b64_audio)
            })
            
            yield sse_data
        
        # Send done event with summary
        done_data = {
            "status": "complete",
            "total_audio_chunks": chunk_count,
            "total_audio_bytes": total_bytes
        }
        done_event = f"event: done\ndata: {json.dumps(done_data)}\n\n"
        yield done_event
        
        logger.info("tts_streaming_complete", extra={
            "request_id": request_id,
            "step": "tts_streaming",
            "total_chunks": chunk_count,
            "total_audio_bytes": total_bytes
        })
    
    except Exception as e:
        logger.error("tts_streaming_error", extra={
            "request_id": request_id,
            "error_type": type(e).__name__,
            "error_message": str(e)
        }, exc_info=True)
        # Send error event in SSE format
        error_event = f"event: error\ndata: {{\"error\": \"{str(e)}\"}}\n\n"
        yield error_event


async def stream_cartesia_tts(text: str, target_lang_iso: str, request_id: str):
    """
    Stream TTS audio from Cartesia SSE endpoint.
    
    Args:
        text: Translated text to convert to speech
        target_lang_iso: Target language ISO code
        request_id: Request ID for logging
    
    Yields:
        Audio chunks (bytes) from Cartesia SSE stream
    """
    tts_service = service_manager.get_tts_service()
    
    logger.info("tts_streaming_start", extra={
        "request_id": request_id,
        "step": "tts_streaming",
        "streaming_enabled": True,
        "target_lang_iso": target_lang_iso
    })
    
    chunk_count = 0
    async for chunk in tts_service.synthesize_stream(text, target_lang_iso):
        chunk_count += 1
        yield chunk
    
    logger.info("tts_streaming_complete", extra={
        "request_id": request_id,
        "step": "tts_streaming",
        "total_chunks": chunk_count
    })


@router.post("/api/v1/translate-audio")
async def translate_audio(
    audio: UploadFile = File(..., description="Audio file (wav, mp3, m4a, flac, webm)"),
    source_lang: str = Form(..., description="ISO language code (e.g., 'ja', 'en', 'hi')"),
    target_lang: str = Form(..., description="ISO language code (e.g., 'ja', 'en', 'hi')"),
    speaker_gender: str = Form("female", description="Speaker gender: 'male' or 'female' (default: female)"),
    speaker: str = Form("client", description="Speaker type: 'agent' or 'client'"),
    session_id: Optional[str] = Form(None, description="Session ID for tracking"),
    agent_name: Optional[str] = Form(None, description="Agent name (optional, for session initialization)"),
    client_name: Optional[str] = Form(None, description="Client name (optional, for session initialization)"),
    stream: bool = Form(True, description="Enable streaming (default: true)")
):
    """
    Translate audio from source language to target language.
    
    Pipeline: Audio → ASR → Translation → TTS → Audio Stream
    
    Args:
        audio: Audio file upload
        source_lang: Source language ISO code
        target_lang: Target language ISO code
        speaker_gender: Speaker gender for TTS voice - "male" or "female"
        speaker: Speaker type - "agent" or "client"
        session_id: Optional session ID for tracking
        agent_name: Optional agent name for session initialization
        client_name: Optional client name for session initialization
        stream: Enable streaming response
    
    Returns:
        Streaming audio response or complete audio file
    """
    request_id = str(uuid.uuid4())
    start_time = time.time()
    
    # Validate speaker_gender
    if speaker_gender not in ["male", "female"]:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid speaker_gender '{speaker_gender}'. Must be 'male' or 'female'."
        )
        
    # Handle Session Logic
    if session_id:
        try:
            session_mgr = service_manager.get_session_manager()
            # Check if session exists - only set language details on first creation (from agent's POV)
            existing_session = session_mgr.get_session(session_id)
            
            if existing_session is None:
                # First time session creation - determine language settings from agent's POV
                # If speaker is "agent": agent speaks in source_lang, wants to hear in target_lang
                # If speaker is "client": agent hears client in target_lang, will respond in source_lang
                if speaker == "agent":
                    # From agent's POV: agent speaks source_lang, wants to hear target_lang
                    session_language = source_lang
                    session_target_language = target_lang
                else:  # speaker == "client"
                    # From agent's POV: agent hears client in target_lang, will respond in source_lang
                    session_language = target_lang
                    session_target_language = source_lang
                
                # Create session with agent's POV language settings
                session_mgr.create_session(
                    session_id=session_id,
                    agent_name=agent_name if agent_name else "Unknown Agent",
                    client_name=client_name if client_name else "Unknown Client",
                    language=session_language,
                    task="translate",
                    target_language=session_target_language
                )
                logger.info("session_created_from_agent_pov", extra={
                    "request_id": request_id,
                    "session_id": session_id,
                    "speaker": speaker,
                    "session_language": session_language,
                    "session_target_language": session_target_language,
                    "request_source_lang": source_lang,
                    "request_target_lang": target_lang
                })
            else:
                # Session already exists, just return (language settings already set from first request)
                logger.info("session_already_exists", extra={
                    "request_id": request_id,
                    "session_id": session_id
                })
        except Exception as e:
            logger.error(f"Failed to handle session {session_id}: {e}")
            # Don't fail the request, just log error
    
    try:
        # 1. Log request received
        logger.info("request_received", extra={
            "request_id": request_id,
            "source_lang": source_lang,
            "target_lang": target_lang,
            "speaker_gender": speaker_gender,
            "audio_filename": audio.filename,
            "content_type": audio.content_type,
            "stream": stream
        })
        
        # 2. Validate and preprocess audio
        logger.info("audio_preprocessing_start", extra={
            "request_id": request_id,
            "step": "audio_preprocessing"
        })
        
        audio_bytes = await audio.read()
        logger.debug("audio_loaded", extra={
            "request_id": request_id,
            "step": "audio_load",
            "audio_size_bytes": len(audio_bytes)
        })
        
        # Get services from service manager
        audio_processor = service_manager.get_audio_processor()
        asr_service = service_manager.get_asr_service()
        translation_service = service_manager.get_translation_service()
        tts_service = service_manager.get_tts_service()
        
        # Validate audio
        from utils.config import get_config
        config = get_config()
        max_duration = config.get("audio.max_duration", 300)
        audio_processor.validate_audio(audio_bytes, max_duration=max_duration)
        
        # Convert to numpy array
        audio_array = audio_processor.file_to_numpy(audio_bytes, target_sr=16000)
        
        # Free audio bytes immediately after conversion
        del audio_bytes
        audio_bytes = None
        
        logger.info("audio_preprocessing_complete", extra={
            "request_id": request_id,
            "step": "audio_preprocessing",
            "duration_seconds": len(audio_array) / 16000,
            "array_shape": audio_array.shape,
            "array_dtype": str(audio_array.dtype)
        })
        
        # 3. Validate source language is supported by Whisper
        logger.info("language_validation_start", extra={
            "request_id": request_id,
            "step": "language_validation",
            "source_lang_iso": source_lang
        })
        
        if not asr_service.is_language_supported(source_lang):
            logger.error("unsupported_whisper_language", extra={
                "request_id": request_id,
                "step": "language_validation",
                "source_lang_iso": source_lang,
                "error": "Language not supported by Whisper model"
            })
            raise HTTPException(
                status_code=400,
                detail=f"Source language '{source_lang}' not supported by ASR model"
            )
        
        logger.info("language_validation_complete", extra={
            "request_id": request_id,
            "step": "language_validation",
            "source_lang_iso": source_lang,
            "is_supported": True
        })
        
        # 4. Map ISO codes to lang_script format (for NLLB)
        logger.info("language_mapping_start", extra={
            "request_id": request_id,
            "step": "language_mapping"
        })
        
        try:
            source_lang_nllb = iso_to_nllb(source_lang)
            target_lang_nllb = iso_to_nllb(target_lang)
            cartesia_lang = iso_to_cartesia(target_lang)
        except ValueError as e:
            logger.error("language_mapping_failed", extra={
                "request_id": request_id,
                "step": "language_mapping",
                "error": str(e)
            })
            raise HTTPException(status_code=400, detail=str(e))
        
        logger.info("language_mapping_complete", extra={
            "request_id": request_id,
            "step": "language_mapping",
            "source_nllb": source_lang_nllb,
            "target_nllb": target_lang_nllb,
            "cartesia_lang": cartesia_lang
        })
        
        # 5. ASR (pass numpy array, use source_lang as Whisper language code)
        logger.info("asr_processing_start", extra={
            "request_id": request_id,
            "step": "asr",
            "source_lang_iso": source_lang
        })
        
        asr_start = time.time()
        from utils.config import get_config
        config = get_config()
        transcription_result = asr_service.transcribe(
            audio_array,
            language=source_lang,
            beam_size=config.get("asr.beam_size", 5),
            task="transcribe",
            condition_on_previous_text=False
        )
        asr_time = time.time() - asr_start
        
        # Extract only needed data and free the full result
        transcription_text = transcription_result['text']
        detected_language = transcription_result.get('language')
        num_segments = len(transcription_result.get('segments', []))
        
        # Free audio array and transcription result immediately
        del audio_array
        audio_array = None
        del transcription_result
        transcription_result = None
        
        # Force garbage collection after ASR
        gc.collect()
        
        logger.info("asr_processing_complete", extra={
            "request_id": request_id,
            "step": "asr",
            "transcription_preview": transcription_text[:100] if len(transcription_text) > 100 else transcription_text,
            "detected_language": detected_language,
            "num_segments": num_segments,
            "processing_time_ms": asr_time * 1000
        })
        
        # 6. Translation (using lang_script codes)
        logger.info("translation_start", extra={
            "request_id": request_id,
            "step": "translation",
            "source_nllb": source_lang_nllb,
            "target_nllb": target_lang_nllb
        })
        
        translation_start = time.time()
        translation_result = translation_service.translate(
            transcription_text,
            source_lang_nllb,
            target_lang_nllb
        )
        translation_time = time.time() - translation_start
        
        # Extract only the translated text
        translated_text = translation_result[0]
        
        # Free translation result
        del translation_result
        translation_result = None
        
        logger.info("translation_complete", extra={
            "request_id": request_id,
            "step": "translation",
            "translated_text_preview": translated_text[:100] if len(translated_text) > 100 else translated_text,
            "processing_time_ms": translation_time * 1000
        })
        
        # Store in Redis if session_id is present
        if session_id:
            try:
                session_mgr = service_manager.get_session_manager()
                session_mgr.add_transcription(
                    session_id=session_id,
                    speaker=speaker,
                    text=transcription_text,
                    translated_text=translated_text,
                    is_final=True,
                    confidence=1.0, # Whisper doesn't give confidence in this flow easily without digging, using 1.0 for now or extract if possible
                    language=source_lang
                )
                logger.info(f"Stored transcription for session {session_id}")
            except Exception as e:
                logger.error(f"Failed to store transcription for session {session_id}: {e}")
        
        # 7. TTS (using Cartesia SSE, voice selected internally)
        logger.info("tts_processing_start", extra={
            "request_id": request_id,
            "step": "tts",
            "target_lang_iso": target_lang,
            "cartesia_lang": cartesia_lang,
            "speaker_gender": speaker_gender
        })
        
        tts_start = time.time()
        
        if stream:
            # Stream TTS audio with progressive SSE events
            total_time = time.time() - start_time
            
            logger.info("response_streaming_start", extra={
                "request_id": request_id,
                "step": "response_streaming",
                "content_type": "text/event-stream",
                "streaming": True,
                "format": "SSE_with_metadata"
            })
            
            # Return SSE stream with metadata and TTS audio
            return StreamingResponse(
                stream_cartesia_tts_sse(
                    translated_text,
                    target_lang,
                    request_id,
                    transcription_text=transcription_text,
                    source_lang=source_lang,
                    asr_time_ms=asr_time * 1000,
                    translation_time_ms=translation_time * 1000,
                    speaker_gender=speaker_gender
                ),
                media_type="text/event-stream",
                headers={
                    "Cache-Control": "no-cache",
                    "X-Request-ID": request_id,
                    "X-Source-Language": source_lang,
                    "X-Target-Language": target_lang,
                    "X-Speaker-Gender": speaker_gender,
                    "X-Stream-Format": "sse_with_metadata"
                }
            )
        else:
            # Collect all audio chunks
            audio_chunks = []
            async for chunk in tts_service.synthesize_stream(translated_text, target_lang, speaker_gender):
                audio_chunks.append(chunk)
            
            tts_time = time.time() - tts_start
            audio_bytes = b''.join(audio_chunks)
            
            logger.info("tts_processing_complete", extra={
                "request_id": request_id,
                "step": "tts",
                "audio_size_bytes": len(audio_bytes),
                "processing_time_ms": tts_time * 1000
            })
            
            # Convert PCM to WAV format
            wav_bytes = audio_processor.pcm_to_wav(
                pcm_bytes=audio_bytes,
                sample_rate=24000,
                channels=1,
                sample_width=4  # 4 bytes for float32
            )
            
            # Free original audio bytes
            del audio_bytes
            audio_bytes = None
            
            total_time = time.time() - start_time
            
            logger.info("response_complete", extra={
                "request_id": request_id,
                "step": "response_complete",
                "total_processing_time_ms": total_time * 1000,
                "asr_time_ms": asr_time * 1000,
                "translation_time_ms": translation_time * 1000,
                "tts_time_ms": tts_time * 1000,
                "status": "success",
                "format": "wav"
            })
            
            # Encode text headers in base64 to handle Unicode characters
            return StreamingResponse(
                io.BytesIO(wav_bytes),
                media_type="audio/wav",
                headers={
                    "Content-Disposition": 'attachment; filename="translated_audio.wav"',
                    "X-Transcription": encode_header_text(transcription_text),
                    "X-Translation": encode_header_text(translated_text),
                    "X-Source-Language": source_lang,
                    "X-Target-Language": target_lang,
                    "X-Speaker-Gender": speaker_gender,
                    "X-Processing-Time": f"{total_time * 1000:.2f}",
                    "X-Transcription-Encoding": "base64",
                    "X-Translation-Encoding": "base64",
                    "X-Audio-Format": "wav"
                }
            )
    
    except HTTPException:
        raise
    except Exception as e:
        error_time = time.time() - start_time
        logger.error("workflow_error", extra={
            "request_id": request_id,
            "step": "error",
            "error_type": type(e).__name__,
            "error_message": str(e),
            "processing_time_before_error_ms": error_time * 1000
        }, exc_info=True)
        
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )

