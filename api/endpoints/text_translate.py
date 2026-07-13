"""
Text translation and language listing endpoints.
Uses the NLLB v4 multilingual model for translation across 17 languages.
"""

import time
import logging
from fastapi import APIRouter, HTTPException

from api.schemas.request import TranslateTextRequest
from api.schemas.response import TranslateTextResponse, SupportedLanguagesResponse
from utils.indian_language_config import (
    resolve_language,
    get_all_languages_info,
)

logger = logging.getLogger(__name__)
router = APIRouter()

# The service is set during startup via set_service()
_indian_translation_service = None


def set_service(service):
    """Called at startup to inject the initialized translation service."""
    global _indian_translation_service
    _indian_translation_service = service


def _get_service():
    if _indian_translation_service is None:
        raise RuntimeError(
            "Translation service not initialized. "
            "The NLLB v4 multilingual model may still be loading."
        )
    return _indian_translation_service


@router.post("/api/v1/translate-text", response_model=TranslateTextResponse)
async def translate_text(request: TranslateTextRequest):
    """
    Translate text between supported languages (17 languages including Japanese).

    Supported: English, Chinese (Simplified), French, Portuguese, Korean,
    Vietnamese, Hindi, Thai, Indonesian, Tamil, Urdu, Nepali, Uzbek,
    Mongolian, Sinhalese, Burmese, Japanese.
    """
    start = time.time()

    # Resolve source language
    try:
        src_nllb, src_resolved, src_proxy_info = resolve_language(request.source_lang)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Resolve target language
    try:
        tgt_nllb, tgt_resolved, tgt_proxy_info = resolve_language(request.target_lang)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    # Same language check (after proxy resolution)
    if src_nllb == tgt_nllb:
        return TranslateTextResponse(
            status="success",
            source_lang=request.source_lang,
            target_lang=request.target_lang,
            source_text=request.text,
            translated_text=request.text,
            processing_time_ms=0.0,
            source_proxy=src_proxy_info,
            target_proxy=tgt_proxy_info,
        )

    service = _get_service()

    logger.info(
        "translate_text_start",
        extra={
            "source_lang": request.source_lang,
            "target_lang": request.target_lang,
            "src_nllb": src_nllb,
            "tgt_nllb": tgt_nllb,
            "src_proxied": src_proxy_info is not None,
            "tgt_proxied": tgt_proxy_info is not None,
            "text_length": len(request.text),
        },
    )

    try:
        translated_text, latency = service.translate(request.text, src_nllb, tgt_nllb)
    except Exception as e:
        logger.error(
            "translate_text_error",
            extra={
                "error_type": type(e).__name__,
                "error_message": str(e),
            },
            exc_info=True,
        )
        raise HTTPException(status_code=500, detail=f"Translation failed: {str(e)}")

    processing_time_ms = (time.time() - start) * 1000

    logger.info(
        "translate_text_complete",
        extra={
            "source_lang": request.source_lang,
            "target_lang": request.target_lang,
            "processing_time_ms": processing_time_ms,
        },
    )

    return TranslateTextResponse(
        status="success",
        source_lang=request.source_lang,
        target_lang=request.target_lang,
        source_text=request.text,
        translated_text=translated_text,
        processing_time_ms=round(processing_time_ms, 2),
        source_proxy=src_proxy_info,
        target_proxy=tgt_proxy_info,
    )


@router.get("/api/v1/supported-languages", response_model=SupportedLanguagesResponse)
async def supported_languages():
    """
    List all source and target languages supported by the translate-text endpoint.

    Returns three categories:
    - **supported**: Natively available in the NLLB model.
    - **fine_tuned**: Added via fine-tuning.
    - **proxied**: Not directly available; transparently routed to the closest
      supported language.
    """
    return get_all_languages_info()
