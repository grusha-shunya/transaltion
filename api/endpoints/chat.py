"""
Chat endpoint - LLM-based conversational agent.
Handles audio chat pipeline: ASR → LLM → TTS (in same language).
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
from utils.language_mapper import iso_to_cartesia
from services.service_manager import get_service_manager

logger = logging.getLogger(__name__)
router = APIRouter()

# Get service manager (services are pre-loaded at startup)
service_manager = get_service_manager()


async def stream_chat_pipeline_sse(
    audio_bytes: bytes,
    source_lang: str,
    speaker_gender: str,
    request_id: str,
    session_id: Optional[str],
    service_manager
):
    """
    Stream the chat pipeline with progressive SSE events.
    
    Pipeline: Audio → ASR → LLM → TTS (same language as input)
    
    Sends events in order:
    1. processing_start - Pipeline started
    2. transcription - ASR result (what client said)
    3. llm_response - LLM response (what agent responds)
    4. audio chunks - TTS audio stream
    5. done - Pipeline complete
    
    Args:
        audio_bytes: Input audio file bytes
        source_lang: Source language ISO code (also used for TTS output)
        speaker_gender: Speaker gender for TTS
        request_id: Request ID for logging
        session_id: Optional session ID for conversation history
        service_manager: Service manager instance
    
    Yields:
        SSE-formatted events with progressive updates
    """
    import json
    
    try:
        # Get services
        audio_processor = service_manager.get_audio_processor()
        asr_service = service_manager.get_asr_service()
        tts_service = service_manager.get_tts_service()
        groq_client = service_manager.groq_client
        session_manager = service_manager.get_session_manager()
        
        # Send processing start event
        start_event = {
            "status": "processing",
            "stage": "started",
            "request_id": request_id
        }
        yield f"event: processing_start\ndata: {json.dumps(start_event, ensure_ascii=False)}\n\n"
        
        # Audio preprocessing
        logger.info("chat_audio_preprocessing", extra={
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
        
        # ASR Processing
        logger.info("chat_asr_start", extra={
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
        
        logger.info("chat_asr_complete", extra={
            "request_id": request_id,
            "step": "asr",
            "processing_time_ms": asr_time * 1000
        })
        
        # Get conversation history if session exists
        conversation_history = []
        if session_id:
            try:
                conversation_history = session_manager.get_transcriptions(session_id, limit=10)
            except Exception as e:
                logger.warning(f"Could not get conversation history: {e}")
        
        # LLM Processing
        logger.info("chat_llm_start", extra={
            "request_id": request_id,
            "step": "llm",
            "language": source_lang
        })
        
        llm_start = time.time()
        llm_response_text = await groq_client.generate_chat_response(
            user_message=transcription_text,
            conversation_history=conversation_history,
            language=source_lang
        )
        llm_time = time.time() - llm_start
        
        # Send LLM response event
        llm_event = {
            "llm_response": llm_response_text,
            "language": source_lang,
            "speaker_gender": speaker_gender,
            "processing_time_ms": llm_time * 1000
        }
        yield f"event: llm_response\ndata: {json.dumps(llm_event, ensure_ascii=False)}\n\n"
        
        logger.info("chat_llm_complete", extra={
            "request_id": request_id,
            "step": "llm",
            "processing_time_ms": llm_time * 1000
        })
        
        # Store in session if session_id provided
        if session_id:
            try:
                # Store client message
                session_manager.add_transcription(
                    session_id=session_id,
                    speaker="client",
                    text=transcription_text,
                    translated_text=None,
                    is_final=True,
                    confidence=1.0,
                    language=source_lang
                )
                # Store agent response
                session_manager.add_transcription(
                    session_id=session_id,
                    speaker="agent",
                    text=llm_response_text,
                    translated_text=None,
                    is_final=True,
                    confidence=1.0,
                    language=source_lang
                )
                logger.info(f"Stored chat conversation for session {session_id}")
            except Exception as e:
                logger.error(f"Failed to store chat conversation: {e}")
        
        # TTS Streaming (in the same language as input)
        logger.info("chat_tts_start", extra={
            "request_id": request_id,
            "step": "tts",
            "speaker_gender": speaker_gender,
            "language": source_lang
        })
        
        chunk_count = 0
        total_bytes = 0
        
        async for audio_chunk in tts_service.synthesize_stream(llm_response_text, source_lang, speaker_gender):
            chunk_count += 1
            total_bytes += len(audio_chunk)
            
            # Base64-encode the audio chunk
            b64_audio = base64.b64encode(audio_chunk).decode('utf-8')
            
            # Send as regular data event (no event type = default message)
            yield f"data: {b64_audio}\n\n"
        
        logger.info("chat_tts_complete", extra={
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
                "llm_ms": llm_time * 1000
            }
        }
        yield f"event: done\ndata: {json.dumps(done_event)}\n\n"
        
        logger.info("chat_pipeline_complete", extra={
            "request_id": request_id,
            "total_chunks": chunk_count
        })
        
    except Exception as e:
        logger.error("chat_pipeline_error", extra={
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


@router.post("/api/v1/chat-audio")
async def chat_audio(
    audio: UploadFile = File(..., description="Audio file (wav, mp3, m4a, flac, webm)"),
    source_lang: str = Form(..., description="ISO language code (e.g., 'ja', 'en', 'hi')"),
    speaker_gender: str = Form("female", description="Speaker gender: 'male' or 'female' (default: female)"),
    session_id: Optional[str] = Form(None, description="Session ID for conversation tracking"),
    agent_name: Optional[str] = Form(None, description="Agent name (optional, for session initialization)"),
    client_name: Optional[str] = Form(None, description="Client name (optional, for session initialization)"),
    stream: bool = Form(True, description="Enable streaming (default: true)")
):
    """
    Chat with LLM-based agent via audio.
    
    Pipeline: Audio → ASR → LLM Response → TTS (same language) → Audio Stream
    
    This endpoint allows natural conversation with an LLM agent where:
    - Client speaks in their language
    - Agent (LLM) responds in the same language
    - Both transcriptions are stored in the session
    
    Args:
        audio: Audio file upload
        source_lang: Language of the audio (also used for response)
        speaker_gender: Speaker gender for TTS voice - "male" or "female"
        session_id: Optional session ID for conversation tracking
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
            existing_session = session_mgr.get_session(session_id)
            
            if existing_session is None:
                # Create new session for chat (no translation, same language for both)
                session_mgr.create_session(
                    session_id=session_id,
                    agent_name=agent_name if agent_name else "AI Agent",
                    client_name=client_name if client_name else "Client",
                    language=source_lang,
                    task="chat",
                    target_language=source_lang  # Same language for chat
                )
                logger.info("chat_session_created", extra={
                    "request_id": request_id,
                    "session_id": session_id,
                    "language": source_lang
                })
        except Exception as e:
            logger.error(f"Failed to handle session {session_id}: {e}")
            # Don't fail the request, just log error
    
    try:
        # Log request received
        logger.info("chat_request_received", extra={
            "request_id": request_id,
            "source_lang": source_lang,
            "speaker_gender": speaker_gender,
            "audio_filename": audio.filename,
            "content_type": audio.content_type,
            "stream": stream,
            "session_id": session_id
        })
        
        # Read audio
        audio_bytes = await audio.read()
        logger.debug("chat_audio_loaded", extra={
            "request_id": request_id,
            "audio_size_bytes": len(audio_bytes)
        })
        
        if stream:
            # Stream chat pipeline with SSE
            logger.info("chat_response_streaming_start", extra={
                "request_id": request_id,
                "content_type": "text/event-stream",
                "streaming": True
            })
            
            return StreamingResponse(
                stream_chat_pipeline_sse(
                    audio_bytes,
                    source_lang,
                    speaker_gender,
                    request_id,
                    session_id,
                    service_manager
                ),
                media_type="text/event-stream",
                headers={
                    "Cache-Control": "no-cache",
                    "X-Request-ID": request_id,
                    "X-Language": source_lang,
                    "X-Speaker-Gender": speaker_gender,
                    "X-Stream-Format": "sse_chat"
                }
            )
        else:
            # Non-streaming implementation - return complete WAV file
            logger.info("chat_non_streaming_start", extra={
                "request_id": request_id,
                "streaming": False
            })
            
            # Get services
            audio_processor = service_manager.get_audio_processor()
            asr_service = service_manager.get_asr_service()
            tts_service = service_manager.get_tts_service()
            groq_client = service_manager.groq_client
            session_manager = service_manager.get_session_manager()
            
            # Validate and preprocess audio
            from utils.config import get_config
            config = get_config()
            max_duration = config.get("audio.max_duration", 300)
            audio_processor.validate_audio(audio_bytes, max_duration=max_duration)
            audio_array = audio_processor.file_to_numpy(audio_bytes, target_sr=16000)
            
            del audio_bytes
            audio_bytes = None
            
            # ASR Processing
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
            
            del audio_array
            audio_array = None
            del transcription_result
            transcription_result = None
            gc.collect()
            
            # Get conversation history if session exists
            conversation_history = []
            if session_id:
                try:
                    conversation_history = session_manager.get_transcriptions(session_id, limit=10)
                except Exception as e:
                    logger.warning(f"Could not get conversation history: {e}")
            
            # LLM Processing
            llm_start = time.time()
            llm_response_text = await groq_client.generate_chat_response(
                user_message=transcription_text,
                conversation_history=conversation_history,
                language=source_lang
            )
            llm_time = time.time() - llm_start
            
            # Store in session if session_id provided
            if session_id:
                try:
                    session_manager.add_transcription(
                        session_id=session_id,
                        speaker="client",
                        text=transcription_text,
                        translated_text=None,
                        is_final=True,
                        confidence=1.0,
                        language=source_lang
                    )
                    session_manager.add_transcription(
                        session_id=session_id,
                        speaker="agent",
                        text=llm_response_text,
                        translated_text=None,
                        is_final=True,
                        confidence=1.0,
                        language=source_lang
                    )
                    logger.info(f"Stored chat conversation for session {session_id}")
                except Exception as e:
                    logger.error(f"Failed to store chat conversation: {e}")
            
            # TTS Processing - collect all chunks
            tts_start = time.time()
            audio_chunks = []
            async for chunk in tts_service.synthesize_stream(llm_response_text, source_lang, speaker_gender):
                audio_chunks.append(chunk)
            
            tts_time = time.time() - tts_start
            audio_pcm_bytes = b''.join(audio_chunks)
            
            # Convert PCM to WAV format
            wav_bytes = audio_processor.pcm_to_wav(
                pcm_bytes=audio_pcm_bytes,
                sample_rate=24000,
                channels=1,
                sample_width=4  # 4 bytes for float32
            )
            
            del audio_pcm_bytes
            audio_pcm_bytes = None
            
            total_time = time.time() - start_time
            
            logger.info("chat_non_streaming_complete", extra={
                "request_id": request_id,
                "total_processing_time_ms": total_time * 1000,
                "asr_time_ms": asr_time * 1000,
                "llm_time_ms": llm_time * 1000,
                "tts_time_ms": tts_time * 1000,
                "status": "success",
                "format": "wav"
            })
            
            # Encode text for headers
            def encode_header_text(text: str, max_length: int = 200) -> str:
                if len(text) <= max_length:
                    truncated = text
                else:
                    truncated = text[:max_length] + "..."
                return base64.b64encode(truncated.encode('utf-8')).decode('ascii')
            
            return StreamingResponse(
                io.BytesIO(wav_bytes),
                media_type="audio/wav",
                headers={
                    "Content-Disposition": 'attachment; filename="chat_response.wav"',
                    "X-Transcription": encode_header_text(transcription_text),
                    "X-LLM-Response": encode_header_text(llm_response_text),
                    "X-Language": source_lang,
                    "X-Speaker-Gender": speaker_gender,
                    "X-Processing-Time": f"{total_time * 1000:.2f}",
                    "X-Transcription-Encoding": "base64",
                    "X-LLM-Response-Encoding": "base64",
                    "X-Audio-Format": "wav"
                }
            )
    
    except HTTPException:
        raise
    except Exception as e:
        error_time = time.time() - start_time
        logger.error("chat_workflow_error", extra={
            "request_id": request_id,
            "error_type": type(e).__name__,
            "error_message": str(e),
            "processing_time_before_error_ms": error_time * 1000
        }, exc_info=True)
        
        raise HTTPException(
            status_code=500,
            detail=f"Internal server error: {str(e)}"
        )
