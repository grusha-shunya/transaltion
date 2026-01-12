"""
Service Manager Module.
Manages initialization and lifecycle of all services.
"""

import logging
import torch
from typing import Optional
from services.asr_service import ASRService
from services.translation_service import TranslationService
from services.tts_service import TTSService
from services.audio_processor import AudioProcessor
from services.session_manager import SessionManager
from services.groq_client import GroqLLMClient
from services.llm_processor import LLMProcessorService
from utils.config import get_config
import asyncio

logger = logging.getLogger(__name__)


class ServiceManager:
    """Manages all service instances."""
    
    def __init__(self):
        """Initialize service manager."""
        self.asr_service: Optional[ASRService] = None
        self.translation_service: Optional[TranslationService] = None
        self.tts_service: Optional[TTSService] = None
        self.audio_processor: Optional[AudioProcessor] = None
        self.session_manager: Optional[SessionManager] = None
        self.groq_client: Optional[GroqLLMClient] = None
        self.llm_processor: Optional[LLMProcessorService] = None
        self.llm_task: Optional[asyncio.Task] = None
        self.config = get_config()
        self._initialized = False
        self._gpu_available = False
    
    def initialize_all_services(self):
        """
        Initialize all services and pre-load models.
        
        Raises:
            Exception: If any service fails to initialize
        """
        if self._initialized:
            logger.warning("services_already_initialized")
            return
        
        logger.info("initializing_all_services", extra={
            "event": "service_initialization_start"
        })
        
        # Check GPU availability
        self._gpu_available = torch.cuda.is_available()
        logger.info("gpu_status_check", extra={
            "event": "gpu_check",
            "gpu_available": self._gpu_available,
            "gpu_count": torch.cuda.device_count() if self._gpu_available else 0
        })
        
        try:
            # 1. Initialize ASR Service
            logger.info("loading_asr_service", extra={
                "event": "asr_service_loading",
                "model_path": self.config.get("asr.model_path"),
                "hindi_model_path": self.config.get("asr.hindi_model_path"),
                "multilingual_model_path": self.config.get("asr.multilingual_model_path"),
                "device": self.config.get("asr.device", "cuda")
            })
            
            self.asr_service = ASRService(
                model_path=self.config.get("asr.model_path"),
                hindi_model_path=self.config.get("asr.hindi_model_path"),
                multilingual_model_path=self.config.get("asr.multilingual_model_path"),
                multilingual_languages=self.config.get("asr.multilingual_languages", []),
                device=self.config.get("asr.device", "cuda"),
                compute_type=self.config.get("asr.compute_type", "float16")
            )
            
            logger.info("asr_service_loaded", extra={
                "event": "asr_service_ready",
                "multilingual_enabled": bool(self.config.get("asr.multilingual_model_path")),
                "multilingual_languages": self.config.get("asr.multilingual_languages", [])
            })
            
            # 2. Initialize Translation Service
            logger.info("loading_translation_service", extra={
                "event": "translation_service_loading",
                "model_path": self.config.get("translation.model_path"),
                "device": self.config.get("translation.device", "cuda")
            })
            
            self.translation_service = TranslationService(
                model_path=self.config.get("translation.model_path"),
                tokenizer_name=self.config.get("translation.tokenizer_name"),
                device=self.config.get("translation.device", "cuda")
            )
            
            logger.info("translation_service_loaded", extra={
                "event": "translation_service_ready"
            })
            
            # 3. Initialize TTS Service
            logger.info("loading_tts_service", extra={
                "event": "tts_service_loading"
            })
            
            self.tts_service = TTSService(
                api_key=self.config.get("tts.api_key"),
                api_version=self.config.get("tts.api_version", "2025-04-16")
            )
            
            logger.info("tts_service_loaded", extra={
                "event": "tts_service_ready"
            })
            
            # 4. Initialize Audio Processor
            logger.info("initializing_audio_processor", extra={
                "event": "audio_processor_loading"
            })
            
            self.audio_processor = AudioProcessor()
            
            logger.info("audio_processor_initialized", extra={
                "event": "audio_processor_ready"
            })
            
            # 5. Initialize Session Manager
            logger.info("initializing_session_manager")
            self.session_manager = SessionManager(redis_url=self.config.get("redis.url"))
            
            # 6. Initialize Groq Client
            logger.info("initializing_groq_client")
            self.groq_client = GroqLLMClient(
                api_key=self.config.get("groq.api_key"),
                model=self.config.get("groq.model")
            )
            
            # 7. Initialize LLM Processor
            logger.info("initializing_llm_processor")
            self.llm_processor = LLMProcessorService(
                session_manager=self.session_manager,
                groq_client=self.groq_client,
                processing_interval=int(self.config.get("llm.processing_interval", 15))
            )
            
            # Start LLM Processor in background
            import asyncio
            self.llm_task = asyncio.create_task(self.llm_processor.start_processing())
            logger.info("llm_processor_started")
            
            self._initialized = True
            
            logger.info("all_services_initialized", extra={
                "event": "service_initialization_complete",
                "asr_ready": self.asr_service is not None,
                "translation_ready": self.translation_service is not None,
                "tts_ready": self.tts_service is not None,
                "audio_processor_ready": self.audio_processor is not None
            })
            
        except Exception as e:
            logger.error("service_initialization_failed", extra={
                "event": "service_initialization_error",
                "error_type": type(e).__name__,
                "error_message": str(e)
            }, exc_info=True)
            raise
    
    def get_asr_service(self) -> ASRService:
        """Get ASR service instance."""
        if not self._initialized or self.asr_service is None:
            raise RuntimeError("ASR service not initialized. Call initialize_all_services() first.")
        return self.asr_service
    
    def get_translation_service(self) -> TranslationService:
        """Get translation service instance."""
        if not self._initialized or self.translation_service is None:
            raise RuntimeError("Translation service not initialized. Call initialize_all_services() first.")
        return self.translation_service
    
    def get_tts_service(self) -> TTSService:
        """Get TTS service instance."""
        if not self._initialized or self.tts_service is None:
            raise RuntimeError("TTS service not initialized. Call initialize_all_services() first.")
        return self.tts_service
    
    def get_audio_processor(self) -> AudioProcessor:
        """Get audio processor instance."""
        if not self._initialized or self.audio_processor is None:
            raise RuntimeError("Audio processor not initialized. Call initialize_all_services() first.")
        return self.audio_processor
    
    def get_session_manager(self) -> SessionManager:
        """Get session manager instance."""
        if not self._initialized or self.session_manager is None:
            raise RuntimeError("Session manager not initialized.")
        return self.session_manager

    
    def is_initialized(self) -> bool:
        """Check if all services are initialized."""
        return self._initialized
    
    def get_service_status(self) -> dict:
        """
        Get status of all services.
        
        Returns:
            Dictionary with service status information
        """
        return {
            "initialized": self._initialized,
            "asr_ready": self.asr_service is not None,
            "translation_ready": self.translation_service is not None,
            "tts_ready": self.tts_service is not None,
            "audio_processor_ready": self.audio_processor is not None,
            "gpu_available": self._gpu_available
        }


# Global service manager instance
_service_manager: Optional[ServiceManager] = None


def get_service_manager() -> ServiceManager:
    """
    Get global service manager instance.
    
    Returns:
        ServiceManager instance
    """
    global _service_manager
    if _service_manager is None:
        _service_manager = ServiceManager()
    return _service_manager

