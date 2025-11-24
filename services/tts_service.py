"""
TTS Service Module.
Handles Cartesia API integration for text-to-speech.
"""

import os
import json
import base64
import logging
from typing import AsyncIterator, Dict, Optional
import httpx
from utils.voice_mapper import get_voice_config
from utils.language_mapper import iso_to_cartesia

logger = logging.getLogger(__name__)


class TTSService:
    """TTS service using Cartesia API."""
    
    def __init__(self, api_key: Optional[str] = None, api_version: str = "2025-04-16"):
        """
        Initialize TTS service.
        
        Args:
            api_key: Cartesia API key (defaults to CARTESIA_API_KEY env var)
            api_version: Cartesia API version
        """
        self.api_key = api_key or os.getenv("CARTESIA_API_KEY")
        if not self.api_key:
            raise ValueError("Cartesia API key not provided. Set CARTESIA_API_KEY environment variable.")
        
        self.api_version = api_version
        self.api_base_url = "https://api.cartesia.ai"
        
        logger.info("tts_service_initialized", extra={
            "api_version": api_version,
            "api_base_url": self.api_base_url
        })
    
    def get_voice_config(self, target_lang_iso: str, gender: str = "female") -> Dict:
        """
        Get voice configuration for target language and gender.
        
        Args:
            target_lang_iso: ISO language code (e.g., "ja", "en", "hi")
            gender: Speaker gender - "male" or "female" (default: "female")
        
        Returns:
            Dictionary with voice configuration
        """
        voice_config = get_voice_config(target_lang_iso, gender)
        
        logger.debug("tts_voice_config_selected", extra={
            "target_lang_iso": target_lang_iso,
            "gender": gender,
            "voice_id": voice_config.get("voice_id"),
            "model_id": voice_config.get("model_id"),
            "emotion": voice_config.get("emotion")
        })
        
        return voice_config
    
    def map_iso_to_cartesia_lang(self, iso_code: str) -> str:
        """
        Map ISO language code to Cartesia language code.
        
        Args:
            iso_code: ISO language code
        
        Returns:
            Cartesia language code
        """
        return iso_to_cartesia(iso_code)
    
    async def synthesize_stream(self, text: str, target_lang_iso: str, gender: str = "female") -> AsyncIterator[bytes]:
        """
        Synthesize speech from text using Cartesia SSE API.
        
        Args:
            text: Text to convert to speech
            target_lang_iso: Target language ISO code
            gender: Speaker gender - "male" or "female" (default: "female")
        
        Yields:
            Audio chunks (bytes) from Cartesia SSE stream
        """
        # Get voice configuration with gender
        voice_config = self.get_voice_config(target_lang_iso, gender)
        cartesia_lang = self.map_iso_to_cartesia_lang(target_lang_iso)
        
        # Prepare Cartesia API request payload
        payload = {
            "model_id": voice_config.get("model_id", "sonic-english"),
            "transcript": text,
            "voice": {
                "mode": "id",
                "id": voice_config.get("voice_id")
            },
            "output_format": {
                "container": "raw",
                "encoding": "pcm_f32le",
                "sample_rate": 24000
            },
            "generation_config": {
                "volume": voice_config.get("volume", 1.0),
                "speed": voice_config.get("speed", 1.0),
                "emotion": voice_config.get("emotion", "neutral")
            },
            "language": cartesia_lang
        }
        
        logger.info("tts_cartesia_request", extra={
            "api_endpoint": f"{self.api_base_url}/tts/sse",
            "model_id": payload["model_id"],
            "language": cartesia_lang,
            "text_length": len(text),
            "voice_id": voice_config.get("voice_id"),
            "gender": gender
        })
        
        # Make async SSE request to Cartesia
        async with httpx.AsyncClient(timeout=60.0) as client:
            try:
                async with client.stream(
                    "POST",
                    f"{self.api_base_url}/tts/sse",
                    headers={
                        "Authorization": f"Bearer {self.api_key}",
                        "Cartesia-Version": self.api_version,
                        "Content-Type": "application/json"
                    },
                    json=payload
                ) as response:
                    if response.status_code != 200:
                        error_text = await response.aread()
                        logger.error("tts_cartesia_api_error", extra={
                            "status_code": response.status_code,
                            "error": error_text.decode() if error_text else "Unknown error"
                        })
                        raise Exception(f"Cartesia API error: {response.status_code} - {error_text.decode() if error_text else 'Unknown error'}")
                    
                    logger.info("tts_streaming_start", extra={
                        "status_code": response.status_code
                    })
                    
                    chunk_index = 0
                    expecting_chunk_data = False
                    
                    async for line in response.aiter_lines():
                        line = line.strip()
                        
                        # Check for event: chunk
                        if line == "event: chunk":
                            expecting_chunk_data = True
                            continue
                        
                        # Parse data line
                        if line.startswith("data: "):
                            try:
                                # Parse SSE data JSON
                                data_json = json.loads(line[6:])
                                
                                # Cartesia format: {"type":"chunk","status_code":206,"done":false,"data":"base64_audio",...}
                                if data_json.get("type") == "chunk" and "data" in data_json:
                                    # Extract base64 audio from the "data" field
                                    base64_audio = data_json["data"]
                                    audio_chunk = base64.b64decode(base64_audio)
                                    chunk_index += 1
                                    
                                    logger.debug("tts_chunk_received", extra={
                                        "chunk_index": chunk_index,
                                        "chunk_size_bytes": len(audio_chunk),
                                        "done": data_json.get("done", False)
                                    })
                                    
                                    yield audio_chunk
                                    
                                    # Check if this is the last chunk
                                    if data_json.get("done", False):
                                        logger.debug("tts_last_chunk_received", extra={
                                            "chunk_index": chunk_index
                                        })
                                        break
                                
                                # Handle done event
                                elif data_json.get("type") == "done":
                                    logger.debug("tts_done_event_received", extra={
                                        "status_code": data_json.get("status_code"),
                                        "done": data_json.get("done", False)
                                    })
                                    break
                                
                                expecting_chunk_data = False
                                
                            except json.JSONDecodeError as e:
                                logger.warning("tts_sse_parse_error", extra={
                                    "error": str(e),
                                    "line": line[:200]  # Truncate for logging
                                })
                                expecting_chunk_data = False
                                continue
                            except Exception as e:
                                logger.error("tts_chunk_processing_error", extra={
                                    "error": str(e),
                                    "error_type": type(e).__name__
                                }, exc_info=True)
                                expecting_chunk_data = False
                                continue
                        elif line == "":
                            # Empty line between SSE events, reset state
                            expecting_chunk_data = False
                    
                    logger.info("tts_streaming_complete", extra={
                        "total_chunks": chunk_index
                    })
            
            except httpx.TimeoutException:
                logger.error("tts_cartesia_timeout", extra={
                    "timeout_seconds": 60.0
                })
                raise Exception("Cartesia API request timed out")
            except Exception as e:
                logger.error("tts_cartesia_request_failed", extra={
                    "error": str(e)
                }, exc_info=True)
                raise

