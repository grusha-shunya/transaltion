"""
Main translation endpoint.
Handles audio translation pipeline: ASR → Translation → TTS.
"""

import time
import uuid
import io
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
    
    # Send metadata events at the beginning
    metadata = {
        "transcription": transcription_text,
        "translation": text,
        "source_language": source_lang,
        "target_language": target_lang_iso,
        "speaker_gender": speaker_gender,
        "processing_time": {
            "asr_ms": asr_time_ms,
            "translation_ms": translation_time_ms
        }
    }
    
    # Send metadata event
    metadata_event = f"event: metadata\ndata: {json.dumps(metadata, ensure_ascii=False)}\n\n"
    yield metadata_event
    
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
        
        transcription_text = transcription_result['text']
        
        logger.info("asr_processing_complete", extra={
            "request_id": request_id,
            "step": "asr",
            "transcription_preview": transcription_text[:100] if len(transcription_text) > 100 else transcription_text,
            "detected_language": transcription_result.get('language'),
            "num_segments": len(transcription_result.get('segments', [])),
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
        
        translated_text = translation_result[0]
        
        logger.info("translation_complete", extra={
            "request_id": request_id,
            "step": "translation",
            "translated_text_preview": translated_text[:100] if len(translated_text) > 100 else translated_text,
            "processing_time_ms": translation_time * 1000
        })
        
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
            # Stream TTS audio in SSE format
            total_time = time.time() - start_time
            
            logger.info("response_streaming_start", extra={
                "request_id": request_id,
                "step": "response_streaming",
                "content_type": "text/event-stream",
                "streaming": True,
                "format": "SSE"
            })
            
            # Encode text headers in base64 to handle Unicode characters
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
                    "X-Transcription": encode_header_text(transcription_text),
                    "X-Translation": encode_header_text(translated_text),
                    "X-Source-Language": source_lang,
                    "X-Target-Language": target_lang,
                    "X-Speaker-Gender": speaker_gender,
                    "X-Processing-Time": f"{total_time * 1000:.2f}",
                    "X-Transcription-Encoding": "base64",
                    "X-Translation-Encoding": "base64"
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
            
            total_time = time.time() - start_time
            
            logger.info("response_complete", extra={
                "request_id": request_id,
                "step": "response_complete",
                "total_processing_time_ms": total_time * 1000,
                "asr_time_ms": asr_time * 1000,
                "translation_time_ms": translation_time * 1000,
                "tts_time_ms": tts_time * 1000,
                "status": "success"
            })
            
            # Encode text headers in base64 to handle Unicode characters
            return StreamingResponse(
                io.BytesIO(audio_bytes),
                media_type="audio/pcm",
                headers={
                    "Content-Disposition": 'attachment; filename="translated_audio.pcm"',
                    "X-Transcription": encode_header_text(transcription_text),
                    "X-Translation": encode_header_text(translated_text),
                    "X-Source-Language": source_lang,
                    "X-Target-Language": target_lang,
                    "X-Speaker-Gender": speaker_gender,
                    "X-Processing-Time": f"{total_time * 1000:.2f}",
                    "X-Transcription-Encoding": "base64",
                    "X-Translation-Encoding": "base64"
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

