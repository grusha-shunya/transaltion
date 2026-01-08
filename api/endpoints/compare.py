"""
ASR Compare endpoint.
Handles concurrent ASR transcription calls for comparison.
"""

import os
import time
import asyncio
import logging
import httpx
from fastapi import APIRouter, UploadFile, File, HTTPException

logger = logging.getLogger(__name__)
router = APIRouter()

# Environment variables
ASR_API_URL = os.getenv("ASR_API_URL", "https://tb.shunyalabs.ai/").rstrip("/")
API_KEY = os.getenv("WS_API_KEY", "z8ylFvD7spI8X4Sx")


async def call_transcribe(client: httpx.AsyncClient, lang: str, file_bytes: bytes, filename: str) -> dict:
    """
    Call the ASR transcribe endpoint.
    
    Args:
        client: httpx async client
        lang: Language code (e.g., "hi", "hi-en")
        file_bytes: Audio file bytes
        filename: Audio file name
    
    Returns:
        JSON response from ASR API
    """
    url = f"{ASR_API_URL}/transcribe"
    headers = {}
    if API_KEY:
        headers["X-API-Key"] = API_KEY

    files = {"file": (filename, file_bytes, "audio/wav")}
    data = {"language_code": lang}

    resp = await client.post(url, headers=headers, data=data, files=files, timeout=120.0)
    resp.raise_for_status()
    return resp.json()


@router.post("/compare")
async def compare(file: UploadFile = File(...)):
    """
    Accept an audio file and call the ASR `/transcribe` endpoint twice concurrently.
    
    Returns JSON with both results keyed by model language code.
    
    Args:
        file: Audio file to transcribe
    
    Returns:
        JSON response with success status, elapsed time, and results for both models
    """
    file_bytes = await file.read()
    filename = file.filename or "upload.wav"

    async with httpx.AsyncClient() as client:
        tasks = [
            call_transcribe(client, "hi", file_bytes, filename),
            call_transcribe(client, "hi-en", file_bytes, filename),
        ]
        start = time.time()
        try:
            res_hi, res_hi_en = await asyncio.gather(*tasks)
        except httpx.HTTPError as e:
            logger.error("ASR API error", extra={
                "event": "asr_api_error",
                "error": str(e)
            })
            raise HTTPException(status_code=502, detail=f"Upstream ASR error: {e}")
        elapsed = time.time() - start

    return {
        "success": True,
        "elapsed_s": elapsed,
        "results": {
            "hi": res_hi,
            "hi-en": res_hi_en
        }
    }

