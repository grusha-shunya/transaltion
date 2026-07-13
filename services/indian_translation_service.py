"""
Multilingual Translation Service Module.
Loads the NLLB v4 multilingual model for translation across 17 languages:
English, Chinese (Simplified), French, Portuguese, Korean, Vietnamese, Hindi,
Thai, Indonesian, Tamil, Urdu, Nepali, Uzbek, Mongolian, Sinhalese, Burmese, Japanese.
"""

import re
import time
import logging
import threading
from typing import Tuple, List
from pathlib import Path

import ctranslate2
from transformers import NllbTokenizer

logger = logging.getLogger(__name__)

CHUNK_THRESHOLD_CHARS = 80
MAX_CHUNK_CHARS = 150
MAX_DECODING_PER_CHUNK = 256
MAX_INPUT_CHARS = 32_000

_inference_lock = threading.Lock()


def _segment_long_text(text: str) -> List[str]:
    """Split by sentence boundaries; fallback by length."""
    text = (text or "").strip()
    if not text or len(text) <= CHUNK_THRESHOLD_CHARS:
        return [text] if text else []
    pattern = r"(?<=[.!?\n。！？])\s*|(?<=[.!?])\s*"
    segments = re.split(pattern, text)
    segments = [s.strip() for s in segments if s.strip()]
    result = []
    for s in segments:
        if len(s) <= MAX_CHUNK_CHARS:
            result.append(s)
        else:
            for i in range(0, len(s), MAX_CHUNK_CHARS):
                result.append(s[i : i + MAX_CHUNK_CHARS].strip())
    return [r for r in result if r]


class IndianTranslationService:
    """Translation service using the fine-tuned NLLB CT2 model for Indian languages."""

    _instance = None
    _translator = None
    _tokenizer = None
    _device = None

    def __new__(cls, model_path: str = None, device: str = None):
        if cls._instance is None:
            cls._instance = super(IndianTranslationService, cls).__new__(cls)
        return cls._instance

    def __init__(self, model_path: str = None, device: str = None):
        if model_path is None:
            model_path = "/home/grusha/nllb-v4-multilang-ct2-int8"
        if device is None:
            import torch
            device = "cuda" if torch.cuda.is_available() else "cpu"

        if IndianTranslationService._translator is None:
            logger.info(
                "loading_indian_translation_model",
                extra={"model_path": model_path, "device": device},
            )
            IndianTranslationService._device = device
            IndianTranslationService._tokenizer = NllbTokenizer.from_pretrained(model_path)
            IndianTranslationService._translator = ctranslate2.Translator(model_path, device=device)
            logger.info(
                "indian_translation_model_loaded",
                extra={"model_path": model_path, "device": device},
            )

    @property
    def translator(self):
        return IndianTranslationService._translator

    @property
    def tokenizer(self):
        return IndianTranslationService._tokenizer

    def _translate_ct2(
        self,
        texts: List[str],
        src_lang: str,
        tgt_lang: str,
        beam_size: int = 1,
        max_decoding_length: int = MAX_DECODING_PER_CHUNK,
    ) -> List[str]:
        """CT2 translate batch. Thread-safe."""
        tok = IndianTranslationService._tokenizer
        trans = IndianTranslationService._translator
        with _inference_lock:
            tok.src_lang = src_lang
            sources = [
                tok.convert_ids_to_tokens(tok(t)["input_ids"])
                for t in texts
            ]
            target_prefix = [[tgt_lang]] * len(texts)
            results = trans.translate_batch(
                sources,
                target_prefix=target_prefix,
                max_batch_size=32,
                beam_size=beam_size,
                max_decoding_length=max_decoding_length,
                return_scores=False,
            )
            out = []
            for r in results:
                target = r.hypotheses[0]
                s = tok.decode(
                    tok.convert_tokens_to_ids(target), skip_special_tokens=True
                )
                out.append(s)
        return out

    def translate(self, text: str, src_lang: str, tgt_lang: str) -> Tuple[str, float]:
        """
        Translate text from source language to target language.
        Uses chunking, batch CT2 inference.
        """
        start_time = time.time()
        text = (text or "").strip()
        if not text:
            return "", 0.0

        if len(text) > MAX_INPUT_CHARS:
            text = text[:MAX_INPUT_CHARS]

        segments = _segment_long_text(text)
        if not segments:
            return "", time.time() - start_time

        if len(segments) == 1:
            translated = self._translate_ct2(
                [text], src_lang, tgt_lang,
                beam_size=1, max_decoding_length=MAX_DECODING_PER_CHUNK,
            )
            result = translated[0]
        else:
            translated = self._translate_ct2(
                segments, src_lang, tgt_lang,
                beam_size=1, max_decoding_length=MAX_DECODING_PER_CHUNK,
            )
            result = " ".join(translated)

        latency = time.time() - start_time
        logger.info(
            "indian_translation_complete",
            extra={
                "src_lang": src_lang,
                "tgt_lang": tgt_lang,
                "input_length": len(text),
                "output_length": len(result),
                "processing_time_ms": latency * 1000,
            },
        )
        return result, latency
