"""
Request schemas for API endpoints.
"""

from pydantic import BaseModel, Field
from typing import Optional


class TranslateAudioRequest(BaseModel):
    """Request schema for translate-audio endpoint."""

    source_lang: str = Field(..., description="ISO 639-1/639-3 language code (e.g., 'ja', 'en', 'hi')")
    target_lang: str = Field(..., description="ISO 639-1/639-3 language code (e.g., 'ja', 'en', 'hi')")
    stream: Optional[bool] = Field(True, description="Enable streaming response (default: true)")


class TranslateAudioDetailedResponse(BaseModel):
    """Response schema for translate-audio-detailed endpoint."""

    status: str
    transcription: str
    translation: str
    audio_url: Optional[str] = None
    audio_base64: Optional[str] = None
    processing_time: dict


class TranslateTextRequest(BaseModel):
    """Request schema for translate-text endpoint."""

    text: str = Field(..., description="Text to translate", min_length=1, max_length=32000)
    source_lang: str = Field(..., description="Source language code (e.g., 'hi', 'en', 'bn', 'doi')")
    target_lang: str = Field(..., description="Target language code (e.g., 'hi', 'en', 'bn', 'doi')")

