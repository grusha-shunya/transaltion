"""
FastAPI application initialization.
"""

import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.endpoints import translate, health, compare, chat, text_translate
from utils.logger import setup_logging
from utils.config import get_config
from services.service_manager import get_service_manager

# Set up logging
config = get_config()
log_level = config.get("logging.level", "INFO")
setup_logging(log_level)

logger = logging.getLogger(__name__)

# Create FastAPI app
app = FastAPI(
    title="Audio Translation API",
    description="End-to-end audio translation: Audio → ASR → Translation → TTS",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health.router)
app.include_router(translate.router)
app.include_router(compare.router)
app.include_router(chat.router)
app.include_router(text_translate.router)


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    logger.info("Audio Translation API starting up", extra={
        "event": "application_startup"
    })
    
    try:
        # Initialize all services and pre-load models
        service_manager = get_service_manager()
        service_manager.initialize_all_services()
        
        # Initialize Indian translation service (separate model for translate-text endpoint)
        try:
            from services.indian_translation_service import IndianTranslationService
            indian_model_path = config.get("indian_translation.model_path")
            indian_device = config.get("indian_translation.device", "cuda")
            if indian_model_path:
                import os
                if os.path.exists(indian_model_path):
                    indian_service = IndianTranslationService(
                        model_path=indian_model_path,
                        device=indian_device,
                    )
                    text_translate.set_service(indian_service)
                    logger.info("Indian translation service initialized", extra={
                        "event": "indian_translation_ready",
                        "model_path": indian_model_path,
                    })
                else:
                    logger.warning("Indian translation model not found yet, translate-text endpoint will be unavailable", extra={
                        "event": "indian_translation_model_missing",
                        "model_path": indian_model_path,
                    })
        except Exception as e:
            logger.warning("Failed to initialize Indian translation service", extra={
                "event": "indian_translation_init_failed",
                "error": str(e),
            })

        logger.info("All services initialized successfully", extra={
            "event": "application_startup_complete",
            "status": "ready"
        })
    except Exception as e:
        logger.error("Failed to initialize services", extra={
            "event": "application_startup_failed",
            "error_type": type(e).__name__,
            "error_message": str(e)
        }, exc_info=True)
        # Re-raise to prevent server from starting with broken services
        raise


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown."""
    logger.info("Audio Translation API shutting down", extra={
        "event": "application_shutdown"
    })

