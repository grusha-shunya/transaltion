"""
Health check endpoint.
"""

import logging
from fastapi import APIRouter
from api.schemas.response import HealthResponse
from services.service_manager import get_service_manager

logger = logging.getLogger(__name__)
router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint.
    
    Returns:
        Health status of the API and services
    """
    service_manager = get_service_manager()
    status = service_manager.get_service_status()
    
    # Determine overall health status
    all_ready = (
        status["asr_ready"] and
        status["translation_ready"] and
        status["tts_ready"] and
        status["audio_processor_ready"]
    )
    
    health_status = "healthy" if all_ready else "degraded"
    
    # Map service status to strings
    services_status = {
        "asr": "ready" if status["asr_ready"] else "not_ready",
        "translation": "ready" if status["translation_ready"] else "not_ready",
        "tts": "ready" if status["tts_ready"] else "not_ready"
    }
    
    return HealthResponse(
        status=health_status,
        services=services_status,
        models_loaded=status["initialized"],
        gpu_available=status["gpu_available"]
    )

