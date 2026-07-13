"""
ASR Service Module.
Provides Qwen3-ASR-based automatic speech recognition with post-processing
and hallucination detection.

Model: abar-uwc/qwen3-asr-rakuten-multilingual-18lang
Supported languages (18): English, Chinese, French, Portuguese, Korean,
Vietnamese, Hindi, Thai, Indonesian, Tamil, Urdu, Nepali, Uzbek, Mongolian,
Sinhala, Burmese, Japanese, Italian
"""

import re
import numpy as np
import gc
import torch
from typing import Dict, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


# ============================================================================
# ISO CODE → QWEN3 LANGUAGE NAME MAPPING
# Qwen3-ASR requires full language names (e.g. "Japanese", not "ja")
# ============================================================================

ISO_TO_QWEN3_LANG = {
    "en": "English",
    "zh": "Chinese",
    "fr": "French",
    "pt": "Portuguese",
    "ko": "Korean",
    "vi": "Vietnamese",
    "hi": "Hindi",
    "th": "Thai",
    "id": "Indonesian",
    "ta": "Tamil",
    "ur": "Urdu",
    "ne": "Nepali",
    "uz": "Uzbek",
    "mn": "Mongolian",
    "si": "Sinhala",
    "my": "Burmese",
    "ja": "Japanese",
    "it": "Italian",
}

# Reverse mapping: Qwen3 language name → ISO code
QWEN3_LANG_TO_ISO = {v: k for k, v in ISO_TO_QWEN3_LANG.items()}


# ============================================================================
# HALLUCINATION DETECTION - Detect and remove hallucinated content
# ============================================================================

# Language-specific average characters per second for hallucination detection
LANG_CHARS_PER_SEC = {
    "zh": 5.0,   # Chinese: ~4-6 characters per second
    "ja": 6.0,   # Japanese: ~5-7 characters per second
    "ko": 5.5,   # Korean: ~5-6 characters per second
}
DEFAULT_CHARS_PER_SEC = 4.0


def detect_hallucination(transcription: str, audio_duration: float,
                         avg_chars_per_second: float = 5.0) -> Tuple[str, bool]:
    """
    Detect and remove hallucinated content from transcription.

    Args:
        transcription: The transcribed text
        audio_duration: Duration of audio in seconds
        avg_chars_per_second: Expected characters per second

    Returns:
        Tuple of (cleaned_text, was_hallucination_detected)
    """
    expected_max_length = int(audio_duration * avg_chars_per_second * 1.5)

    hallucination_detected = False
    cleaned = transcription

    # 1. Remove duplicate punctuation (common hallucination pattern)
    if re.search(r'([？！。，；])\1+', cleaned):
        hallucination_detected = True
        cleaned = re.sub(r'([？！。，；])\1+', r'\1', cleaned)
        logger.debug("hallucination_duplicate_punctuation_removed")

    # 2. If text is much longer than expected, likely hallucination
    if len(cleaned) > expected_max_length:
        hallucination_detected = True
        logger.debug("hallucination_text_too_long", extra={
            "text_length": len(cleaned),
            "expected_max": expected_max_length,
        })
        sentences = re.split(r'[？！。]', cleaned)
        if len(sentences) > 1:
            kept_sentences = []
            total_length = 0
            for sent in sentences:
                if total_length + len(sent) <= expected_max_length:
                    kept_sentences.append(sent)
                    total_length += len(sent)
                else:
                    break
            if kept_sentences:
                cleaned = ''.join(kept_sentences)
                match = re.search(r'[？！。]', transcription[len(cleaned):])
                if match:
                    cleaned += match.group()

    # 3. Remove trailing incomplete sentences
    if not (cleaned.endswith('。') or cleaned.endswith('？') or cleaned.endswith('！')):
        last_punct = max(
            cleaned.rfind('。'),
            cleaned.rfind('？'),
            cleaned.rfind('！')
        )
        if last_punct > len(cleaned) * 0.6:
            cleaned = cleaned[:last_punct + 1]
            hallucination_detected = True
            logger.debug("hallucination_trailing_sentence_removed")

    # 4. Detect repetitive patterns (common in hallucination)
    words = cleaned.split()
    if len(words) > 5:
        for i in range(len(words) - 5):
            trigram = ' '.join(words[i:i+3])
            if trigram in ' '.join(words[i+3:]):
                hallucination_detected = True
                logger.debug("hallucination_repetitive_pattern", extra={"pattern": trigram})
                break

    return cleaned, hallucination_detected

# ============================================================================
# SIMPLE TERM DICTIONARY - All variants → Canonical form
# Sorted by length (longest first) during processing
# ============================================================================

TERM_REPLACEMENTS = {
    # Rakuten Saikyo Plan - ALL variations
    "楽天最強プラン": "Rakuten Saikyo Plan",
    "楽天最急プラン": "Rakuten Saikyo Plan",
    "楽天サイキョウプラン": "Rakuten Saikyo Plan",
    "最強プラン": "Rakuten Saikyo Plan",
    "最急プラン": "Rakuten Saikyo Plan",
    "サイキョウプラン": "Rakuten Saikyo Plan",
    "サイキョープラン": "Rakuten Saikyo Plan",
    "さいきょうプラン": "Rakuten Saikyo Plan",
    "Rakuten strongest plan": "Rakuten Saikyo Plan",
    "Rakuten fastest plan": "Rakuten Saikyo Plan",
    "Rakuten Strongest Plan": "Rakuten Saikyo Plan",
    "Rakuten Fastest Plan": "Rakuten Saikyo Plan",
    "strongest plan": "Rakuten Saikyo Plan",
    "fastest plan": "Rakuten Saikyo Plan",
    "Strongest Plan": "Rakuten Saikyo Plan",
    "Fastest Plan": "Rakuten Saikyo Plan",
    "the strongest plan": "Rakuten Saikyo Plan",
    "the fastest plan": "Rakuten Saikyo Plan",
    "most powerful plan": "Rakuten Saikyo Plan",
    "乐天最强计划": "Rakuten Saikyo Plan",
    "乐天最强方案": "Rakuten Saikyo Plan",
    "最强计划": "Rakuten Saikyo Plan",
    "最强方案": "Rakuten Saikyo Plan",
    "樂天最強計劃": "Rakuten Saikyo Plan",
    "最強計劃": "Rakuten Saikyo Plan",
    "라쿠텐 사이쿄 플랜": "Rakuten Saikyo Plan",
    "라쿠텐 최강 플랜": "Rakuten Saikyo Plan",
    "최강 플랜": "Rakuten Saikyo Plan",
    "최강플랜": "Rakuten Saikyo Plan",
    "사이쿄 플랜": "Rakuten Saikyo Plan",
    "राकुटेन साइक्यो प्लान": "Rakuten Saikyo Plan",
    "रकुतन साईकियो प्लान": "Rakuten Saikyo Plan",
    "साइक्यो प्लान": "Rakuten Saikyo Plan",
    "साईकियो प्लान": "Rakuten Saikyo Plan",
    "सबसे मजबूत प्लान": "Rakuten Saikyo Plan",
    "psycio plan": "Rakuten Saikyo Plan",
    "Psycio Plan": "Rakuten Saikyo Plan",
    "psycio": "Saikyo",
    "Psycio": "Saikyo",

    # Rakuten Link
    "楽天リンク": "Rakuten Link",
    "楽天Link": "Rakuten Link",
    "楽天link": "Rakuten Link",
    "ラクテンリンク": "Rakuten Link",
    "乐天Link": "Rakuten Link",
    "라쿠텐 링크": "Rakuten Link",
    "라쿠텐링크": "Rakuten Link",
    "Rakuten ring": "Rakuten Link",

    # Rakuten (standalone)
    "楽天": "Rakuten",
    "ラクテン": "Rakuten",
    "らくてん": "Rakuten",
    "乐天": "Rakuten",
    "樂天": "Rakuten",
    "라쿠텐": "Rakuten",
    "राकुटेन": "Rakuten",

    # Saikyo (standalone)
    "最強": "Saikyo",
    "最急": "Saikyo",
    "サイキョウ": "Saikyo",
    "サイキョー": "Saikyo",
    "さいきょう": "Saikyo",
    "最强": "Saikyo",
    "최강": "Saikyo",
    "사이쿄": "Saikyo",
    "साइक्यो": "Saikyo",

    # Shinjuku
    "新宿": "Shinjuku",
    "シンジュク": "Shinjuku",
    "しんじゅく": "Shinjuku",
    "신주쿠": "Shinjuku",
    "신주꾸": "Shinjuku",
    "शिंजुकु": "Shinjuku",

    # Shibuya
    "渋谷": "Shibuya",
    "シブヤ": "Shibuya",
    "しぶや": "Shibuya",
    "涩谷": "Shibuya",
    "澀谷": "Shibuya",
    "시부야": "Shibuya",

    # Tokyo
    "東京": "Tokyo",
    "とうきょう": "Tokyo",
    "トウキョウ": "Tokyo",
    "东京": "Tokyo",
    "도쿄": "Tokyo",
    "동경": "Tokyo",
    "टोक्यो": "Tokyo",
    "Tokio": "Tokyo",

    # Osaka
    "大阪": "Osaka",
    "おおさか": "Osaka",
    "オオサカ": "Osaka",
    "오사카": "Osaka",

    # Nagoya
    "名古屋": "Nagoya",
    "なごや": "Nagoya",
    "ナゴヤ": "Nagoya",
    "나고야": "Nagoya",

    # Fukuoka
    "福岡": "Fukuoka",
    "ふくおか": "Fukuoka",
    "フクオカ": "Fukuoka",
    "후쿠오카": "Fukuoka",

    # Yokohama
    "横浜": "Yokohama",
    "よこはま": "Yokohama",
    "ヨコハマ": "Yokohama",
    "요코하마": "Yokohama",

    # Kyoto
    "京都": "Kyoto",
    "きょうと": "Kyoto",
    "キョウト": "Kyoto",
    "교토": "Kyoto",

    # Futako-Tamagawa
    "二子玉川": "Futako-Tamagawa",
    "ふたこたまがわ": "Futako-Tamagawa",
    "フタコタマガワ": "Futako-Tamagawa",
    "후타코타마가와": "Futako-Tamagawa",

    # Ikebukuro
    "池袋": "Ikebukuro",
    "いけぶくろ": "Ikebukuro",
    "イケブクロ": "Ikebukuro",
    "이케부쿠로": "Ikebukuro",

    # Akihabara
    "秋葉原": "Akihabara",
    "あきはばら": "Akihabara",
    "アキハバラ": "Akihabara",
    "아키하바라": "Akihabara",
}

def simple_postprocess(text):
    """
    Dead simple post-processing: replace all variants with canonical form.
    Processes longest patterns first to avoid partial replacements.
    """
    if not text:
        return text

    result = text
    replacements_made = []

    # Sort by length (longest first) to avoid partial replacements
    sorted_terms = sorted(TERM_REPLACEMENTS.items(), key=lambda x: -len(x[0]))

    for variant, canonical in sorted_terms:
        if variant in result and variant != canonical:
            result = result.replace(variant, canonical)
            replacements_made.append(f"{variant}→{canonical}")

    if replacements_made:
        logger.debug("asr_postprocess", extra={
            "replacements": ', '.join(replacements_made[:5]),
            "total_replacements": len(replacements_made)
        })

    return result


class ASRService:
    """ASR service using Qwen3-ASR for multilingual speech recognition."""

    _instance = None
    _model = None
    _device = None

    def __new__(cls, model_path: str = None, device: str = "cuda"):
        """Singleton pattern to ensure model is loaded only once."""
        if cls._instance is None:
            cls._instance = super(ASRService, cls).__new__(cls)
        return cls._instance

    def __init__(self, model_path: str = None, device: str = "cuda", **kwargs):
        """
        Initialize ASR service with Qwen3-ASR model.

        Args:
            model_path: Path to Qwen3-ASR model directory
            device: "cuda" or "cpu"
            **kwargs: Ignored (for backward compatibility with old config params)
        """
        if self._model is None:
            if model_path is None:
                model_path = "/home/grusha/qwen3-asr-rakuten-multilingual-18lang"

            from qwen_asr import Qwen3ASRModel

            use_bf16 = device.startswith("cuda") and torch.cuda.is_available()
            dtype = torch.bfloat16 if use_bf16 else torch.float32
            actual_device = device if torch.cuda.is_available() else "cpu"

            logger.info("loading_asr_model", extra={
                "model_path": model_path,
                "device": actual_device,
                "dtype": str(dtype),
                "model_type": "qwen3-asr",
            })

            ASRService._device = actual_device
            ASRService._model = Qwen3ASRModel.from_pretrained(
                model_path,
                dtype=dtype,
                device_map=actual_device,
                max_inference_batch_size=16,
                max_new_tokens=440,
            )

            logger.info("asr_model_loaded", extra={
                "model_path": model_path,
                "device": actual_device,
                "model_type": "qwen3-asr",
            })

            self.allowed_languages = ISO_TO_QWEN3_LANG.copy()

    @property
    def model(self):
        """Get ASR model instance."""
        return self._model

    def transcribe(self, audio_array: np.ndarray, language: Optional[str] = None,
                   task: str = "transcribe", beam_size: int = 3,
                   condition_on_previous_text: bool = False,
                   apply_postprocessing: bool = True,
                   apply_hallucination_filter: bool = True) -> Dict:
        """
        Transcribe audio from numpy array with optional post-processing
        and hallucination detection.

        Args:
            audio_array: Audio data as numpy array (float32, normalized to [-1, 1], 16kHz mono)
            language: ISO language code (e.g., "ja", "en", "hi")
            task: "transcribe" (kept for API compatibility)
            beam_size: Ignored (Qwen3-ASR uses its own decoding strategy)
            condition_on_previous_text: Ignored (Qwen3-ASR handles context differently)
            apply_postprocessing: Whether to apply term replacement post-processing
            apply_hallucination_filter: Whether to apply hallucination detection/removal

        Returns:
            Dict with keys:
                - text: Full transcribed text (post-processed if enabled)
                - language: Detected language code (ISO format)
                - language_probability: Language detection confidence (1.0 for Qwen3)
                - segments: List with single segment dict
                - hallucination_detected: Whether hallucination was detected and cleaned
        """
        # Convert ISO code to Qwen3 language name
        qwen3_lang = None
        if language:
            qwen3_lang = ISO_TO_QWEN3_LANG.get(language)
            if qwen3_lang is None:
                logger.warning("unsupported_asr_language", extra={
                    "language": language,
                    "supported": list(ISO_TO_QWEN3_LANG.keys()),
                })
                # Let Qwen3 auto-detect if we don't have a mapping
                qwen3_lang = None

        logger.debug("asr_transcription_start", extra={
            "language": language,
            "qwen3_language": qwen3_lang,
            "task": task,
            "audio_shape": audio_array.shape,
            "audio_dtype": str(audio_array.dtype),
            "model_type": "qwen3-asr",
            "postprocessing_enabled": apply_postprocessing,
        })

        # Qwen3-ASR accepts (numpy_array, sample_rate) tuples
        audio_input = (audio_array, 16000)

        results = ASRService._model.transcribe(
            audio=audio_input,
            language=qwen3_lang,
        )

        # Extract result (single audio → single result)
        result = results[0]
        full_text = result.text.strip() if result.text else ""

        # Convert detected language back to ISO code
        detected_lang_name = result.language or ""
        # Handle multi-language detection (e.g. "Chinese,English")
        primary_lang_name = detected_lang_name.split(",")[0].strip() if detected_lang_name else ""
        detected_iso = QWEN3_LANG_TO_ISO.get(primary_lang_name, language or "en")

        # Apply post-processing
        if apply_postprocessing and full_text:
            full_text = simple_postprocess(full_text)

        # Hallucination detection
        hallucination_detected = False
        if apply_hallucination_filter and full_text:
            audio_duration = len(audio_array) / 16000.0
            avg_cps = LANG_CHARS_PER_SEC.get(detected_iso, DEFAULT_CHARS_PER_SEC)
            full_text, hallucination_detected = detect_hallucination(
                full_text, audio_duration, avg_cps
            )
            if hallucination_detected:
                logger.info("hallucination_cleaned", extra={
                    "language": detected_iso,
                    "audio_duration": audio_duration,
                })

        # Build segment list (Qwen3 returns full text, not segments)
        audio_duration = len(audio_array) / 16000.0
        segment_list = [{
            "start": 0.0,
            "end": audio_duration,
            "text": full_text,
        }] if full_text else []

        output = {
            "text": full_text,
            "language": detected_iso,
            "language_probability": 1.0,
            "segments": segment_list,
            "hallucination_detected": hallucination_detected,
        }

        logger.debug("asr_transcription_complete", extra={
            "detected_language": detected_iso,
            "detected_language_name": detected_lang_name,
            "transcription_length": len(full_text),
            "model_type": "qwen3-asr",
            "postprocessing_applied": apply_postprocessing,
            "hallucination_detected": hallucination_detected,
        })

        gc.collect()
        return output

    def detect_language(self, audio_array: np.ndarray) -> str:
        """
        Detect language from audio array.

        Args:
            audio_array: Audio data as numpy array

        Returns:
            ISO language code (e.g., "ja", "en")
        """
        audio_input = (audio_array, 16000)
        results = ASRService._model.transcribe(audio=audio_input)
        result = results[0]

        detected_lang_name = result.language or ""
        primary_lang_name = detected_lang_name.split(",")[0].strip()
        detected_iso = QWEN3_LANG_TO_ISO.get(primary_lang_name, "en")

        gc.collect()
        return detected_iso

    def is_language_supported(self, language_code: str) -> bool:
        """
        Check if language code is supported by Qwen3-ASR model.

        Args:
            language_code: ISO language code

        Returns:
            True if supported, False otherwise
        """
        return language_code.lower() in ISO_TO_QWEN3_LANG
