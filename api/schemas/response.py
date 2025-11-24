"""
Response schemas for API endpoints.
"""

from pydantic import BaseModel
from typing import Optional, Dict


class ErrorResponse(BaseModel):
    """Error response schema."""
    
    error: Dict[str, str]


class HealthResponse(BaseModel):
    """Health check response schema."""
    
    status: str
    services: Dict[str, str]
    models_loaded: bool
    gpu_available: bool

