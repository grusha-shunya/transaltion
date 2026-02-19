"""
Response schemas for API endpoints.
"""

from pydantic import BaseModel
from typing import Optional, Dict, List


class ErrorResponse(BaseModel):
    """Error response schema."""

    error: Dict[str, str]


class HealthResponse(BaseModel):
    """Health check response schema."""

    status: str
    services: Dict[str, str]
    models_loaded: bool
    gpu_available: bool


class TranslateTextResponse(BaseModel):
    """Response schema for translate-text endpoint."""

    status: str
    source_lang: str
    target_lang: str
    source_text: str
    translated_text: str
    processing_time_ms: float
    source_proxy: Optional[str] = None
    target_proxy: Optional[str] = None


class LanguageInfo(BaseModel):
    """Schema for a single language entry."""

    code: str
    name: str
    nllb_code: Optional[str] = None
    family: Optional[str] = None
    type: str
    proxy_code: Optional[str] = None
    proxy_name: Optional[str] = None
    reason: Optional[str] = None


class SupportedLanguagesResponse(BaseModel):
    """Response schema for supported-languages endpoint."""

    supported: List[LanguageInfo]
    fine_tuned: List[LanguageInfo]
    proxied: List[LanguageInfo]
    total_supported: int
    total_proxied: int
    total_accepted: int

