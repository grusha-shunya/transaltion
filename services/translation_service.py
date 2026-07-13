"""
Translation Service Module.
Wraps NLLB v4 multilingual (CTranslate2 INT8) with chunking and Rakuten term post-processing.
Supports 17 languages: English, Chinese (Simplified), French, Portuguese, Korean,
Vietnamese, Hindi, Thai, Indonesian, Tamil, Urdu, Nepali, Uzbek, Mongolian,
Sinhalese, Burmese, and Japanese.
"""

import re
import time
import logging
import threading
from typing import Tuple, List
from pathlib import Path

from ctranslate2 import Translator
from transformers import AutoTokenizer
from huggingface_hub import snapshot_download

logger = logging.getLogger(__name__)

# Default local model path for NLLB v4 multilingual CT2 INT8
DEFAULT_LOCAL_MODEL_PATH = "/home/grusha/nllb-v4-multilang-ct2-int8"

# Fallback HuggingFace model repo
DEFAULT_HF_MODEL_REPO = "shunyalabs/vak-translate-rakuten-v2"

# Chunking for long text (no truncation) - same as gradio script
CHUNK_THRESHOLD_CHARS = 80
MAX_CHUNK_CHARS = 150
MAX_DECODING_PER_CHUNK = 256
MAX_INPUT_CHARS = 32_000

# Serialize NLLB inference (avoid OOM and tokenizer races)
_inference_lock = threading.Lock()

# ============================================================================
# TERM REPLACEMENTS - All variants → Canonical form (same as gradio script)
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
    # Tagalog (transliterations and native phrasing)
    "Rakuten pinakamalakas na plano": "Rakuten Saikyo Plan",
    "pinakamalakas na plano": "Rakuten Saikyo Plan",
    "Rakuten pinakamagandang plano": "Rakuten Saikyo Plan",
    "pinakamagandang plano": "Rakuten Saikyo Plan",
    "Rakuten Saikyo Plano": "Rakuten Saikyo Plan",
    "Saikyo Plano": "Rakuten Saikyo Plan",
    "Rakuten Saykyo Plan": "Rakuten Saikyo Plan",
    "Rakuten Sayko Plan": "Rakuten Saikyo Plan",
    "Saykyo Plano": "Rakuten Saikyo Plan",
    "Sayko Plano": "Rakuten Saikyo Plan",
    "Rakuten Saikyo plano": "Rakuten Saikyo Plan",
    "Plano ng Rakuten Saikyo": "Rakuten Saikyo Plan",
    "plano ng Rakuten Saikyo": "Rakuten Saikyo Plan",
    # Rakuten Link
    "楽天リンク": "Rakuten Link",
    "楽天Link": "Rakuten Link",
    "楽天link": "Rakuten Link",
    "ラクテンリンク": "Rakuten Link",
    "乐天Link": "Rakuten Link",
    "라쿠텐 링크": "Rakuten Link",
    "라쿠텐링크": "Rakuten Link",
    "Rakuten ring": "Rakuten Link",
    "Rakuten Lingk": "Rakuten Link",
    "Rakuten Lyngk": "Rakuten Link",
    "Rakuten Linc": "Rakuten Link",
    "Rakuten Linya": "Rakuten Link",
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
    "Saykyo": "Saikyo",
    "Sayko": "Saikyo",
    "saykyo": "Saikyo",
    "sayko": "Saikyo",
    # Rakuten Mobile
    "楽天モバイル": "Rakuten Mobile",
    "ラクテンモバイル": "Rakuten Mobile",
    "乐天移动": "Rakuten Mobile",
    "乐天手机": "Rakuten Mobile",
    "라쿠텐 모바일": "Rakuten Mobile",
    "라쿠텐모바일": "Rakuten Mobile",
    "Rakuten Mobil": "Rakuten Mobile",
    "Rakuten Mobail": "Rakuten Mobile",
    # Rakuten Card
    "楽天カード": "Rakuten Card",
    "ラクテンカード": "Rakuten Card",
    "乐天卡": "Rakuten Card",
    "라쿠텐 카드": "Rakuten Card",
    "Rakuten Kard": "Rakuten Card",
    "Rakuten Carde": "Rakuten Card",
    # Rakuten Pay
    "楽天ペイ": "Rakuten Pay",
    "乐天支付": "Rakuten Pay",
    "라쿠텐 페이": "Rakuten Pay",
    "Rakuten Pei": "Rakuten Pay",
    "Rakuten Peys": "Rakuten Pay",
    # Rakuten Point
    "楽天ポイント": "Rakuten Point",
    "乐天积分": "Rakuten Point",
    "라쿠텐 포인트": "Rakuten Point",
    "Rakuten Puntos": "Rakuten Point",
    "Rakuten Punto": "Rakuten Point",
    # Rakuten Ichiba
    "楽天市場": "Rakuten Ichiba",
    "乐天市场": "Rakuten Ichiba",
    "라쿠텐 이치바": "Rakuten Ichiba",
    "Rakuten Ichiwa": "Rakuten Ichiba",
    "Rakuten Market": "Rakuten Ichiba",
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


def simple_postprocess(text: str) -> str:
    """
    Replace all term variants with canonical form.
    Processes longest patterns first to avoid partial replacements.
    Same logic as gradio script; uses logger instead of print.
    """
    if not text:
        return text
    result = text
    replacements_made = []
    sorted_terms = sorted(TERM_REPLACEMENTS.items(), key=lambda x: -len(x[0]))
    for variant, canonical in sorted_terms:
        if variant in result and variant != canonical:
            result = result.replace(variant, canonical)
            replacements_made.append(f"{variant}→{canonical}")
    if replacements_made:
        logger.debug(
            "postprocess replacements: %s",
            ", ".join(replacements_made[:5]) + ("..." if len(replacements_made) > 5 else ""),
        )
    return result


def _segment_long_text(text: str) -> List[str]:
    """
    Split by sentence boundaries; fallback by length so each chunk is fully translated.
    Same as gradio script _segment_long_text().
    """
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


class TranslationService:
    """Translation service using NLLB v4 multilingual CT2 INT8 with chunking and term post-processing."""

    _instance = None
    _translator = None
    _tokenizer = None
    _device = None

    def __new__(cls, model_path: str = None, hf_model_repo: str = None, device: str = None):
        if cls._instance is None:
            cls._instance = super(TranslationService, cls).__new__(cls)
        return cls._instance

    def __init__(self, model_path: str = None, hf_model_repo: str = None, device: str = None):
        if device is None:
            import torch
            device = "cuda" if torch.cuda.is_available() else "cpu"

        if TranslationService._translator is None:
            # Use local model path first, then fallback to HuggingFace download
            if model_path is None:
                import os
                if os.path.exists(DEFAULT_LOCAL_MODEL_PATH):
                    model_path = DEFAULT_LOCAL_MODEL_PATH
                    logger.info(
                        "using_local_translation_model",
                        extra={"model_path": model_path},
                    )
                else:
                    hf_repo = hf_model_repo or DEFAULT_HF_MODEL_REPO
                    logger.info(
                        "downloading_translation_model",
                        extra={"hf_repo": hf_repo},
                    )
                    model_path = snapshot_download(hf_repo)
                    logger.info(
                        "translation_model_downloaded",
                        extra={"hf_repo": hf_repo, "local_path": model_path},
                    )

            logger.info(
                "loading_translation_model",
                extra={"model_path": model_path, "device": device},
            )
            TranslationService._device = device
            TranslationService._translator = Translator(model_path, device=device)
            TranslationService._tokenizer = AutoTokenizer.from_pretrained(model_path)
            logger.info(
                "translation_model_loaded",
                extra={"model_path": model_path, "device": device},
            )

    @property
    def translator(self):
        return TranslationService._translator

    @property
    def tokenizer(self):
        return TranslationService._tokenizer

    def _translate_ct2(
        self,
        texts: List[str],
        src_lang: str,
        tgt_lang: str,
        beam_size: int = 1,
        max_decoding_length: int = MAX_DECODING_PER_CHUNK,
    ) -> List[str]:
        """CT2 translate batch. Thread-safe. Applies simple_postprocess to each output."""
        tok = TranslationService._tokenizer
        trans = TranslationService._translator
        with _inference_lock:
            tok.src_lang = src_lang
            sources = [
                tok.convert_ids_to_tokens(tok.encode(t))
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
                s = simple_postprocess(s)
                out.append(s)
        return out

    def translate(self, text: str, src_lang: str, tgt_lang: str) -> Tuple[str, float]:
        """
        Translate text from source language to target language.
        Uses chunking (no truncation), batch CT2 inference, and term post-processing.
        Same flow as gradio process_text / translate().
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
                [text],
                src_lang,
                tgt_lang,
                beam_size=1,
                max_decoding_length=MAX_DECODING_PER_CHUNK,
            )
            result = translated[0]
        else:
            translated = self._translate_ct2(
                segments,
                src_lang,
                tgt_lang,
                beam_size=1,
                max_decoding_length=MAX_DECODING_PER_CHUNK,
            )
            result = " ".join(translated)

        latency = time.time() - start_time
        logger.info(
            "translation_complete",
            extra={
                "src_lang": src_lang,
                "tgt_lang": tgt_lang,
                "input_length": len(text),
                "output_length": len(result),
                "processing_time_ms": latency * 1000,
            },
        )
        return result, latency

    def translate_batch(
        self, texts: List[str], src_lang: str, tgt_lang: str
    ) -> List[Tuple[str, float]]:
        """Translate multiple texts; each is chunked and post-processed like translate()."""
        logger.info(
            "translation_batch_start",
            extra={"src_lang": src_lang, "tgt_lang": tgt_lang, "batch_size": len(texts)},
        )
        results = []
        for text in texts:
            results.append(self.translate(text, src_lang, tgt_lang))
        logger.info(
            "translation_batch_complete",
            extra={"src_lang": src_lang, "tgt_lang": tgt_lang, "batch_size": len(texts)},
        )
        return results
