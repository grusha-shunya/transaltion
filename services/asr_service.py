"""
ASR Service Module.
Provides Whisper-based automatic speech recognition with post-processing.
"""

import numpy as np
import gc
from typing import Dict, Optional
from faster_whisper import WhisperModel, BatchedInferencePipeline
import logging

logger = logging.getLogger(__name__)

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
    """ASR service using faster-whisper with multilingual model support."""
    
    _instance = None
    _init_model = None
    _model = None
    _hindi_init_model = None
    _hindi_model = None
    _multilingual_init_model = None
    _multilingual_model = None
    _multilingual_languages = set()  # Languages that use multilingual model
    MAX_SEGMENTS = 1000  # Limit segments to prevent memory issues with very long audio
    
    def __new__(cls, model_path: str = None, hindi_model_path: str = None, 
                multilingual_model_path: str = None, multilingual_languages: list = None,
                device: str = "cuda", compute_type: str = "float16"):
        """Singleton pattern to ensure model is loaded only once."""
        if cls._instance is None:
            cls._instance = super(ASRService, cls).__new__(cls)
        return cls._instance
    
    def __init__(self, model_path: str = None, hindi_model_path: str = None,
                 multilingual_model_path: str = None, multilingual_languages: list = None,
                 device: str = "cuda", compute_type: str = "int8_float16"):
        """
        Initialize ASR service with Whisper models.
        
        Args:
            model_path: Path to CTranslate2 Whisper model (default model)
            hindi_model_path: Path to Hindi-specific Whisper model
            multilingual_model_path: Path to multilingual Whisper model for specific languages
            multilingual_languages: List of language codes to use multilingual model
            device: "cuda" or "cpu"
            compute_type: "float16", "float32", "int8", etc.
        """
        if self._model is None:
            if model_path is None:
                model_path = "/home/uwcuser/shunyalabs_demo/backend/model/medasr-v3-ct2"
            
            # Load default model
            logger.info("loading_asr_model", extra={
                "model_path": model_path,
                "device": device,
                "compute_type": compute_type
            })
            
            self._init_model = WhisperModel(model_path, device=device, compute_type=compute_type, num_workers=2, cpu_threads=4)
            self._model = BatchedInferencePipeline(
                self._init_model,
            )
            
            logger.info("asr_model_loaded", extra={
                "model_path": model_path,
                "device": device,
                "compute_type": compute_type
            })
            
            # Load Hindi-specific model if path provided
            if hindi_model_path:
                logger.info("loading_hindi_asr_model", extra={
                    "model_path": hindi_model_path,
                    "device": device,
                    "compute_type": compute_type
                })
                
                self._hindi_init_model = WhisperModel(hindi_model_path, device=device, compute_type=compute_type, num_workers=2, cpu_threads=4)
                self._hindi_model = BatchedInferencePipeline(
                    self._hindi_init_model,
                )
                
                logger.info("hindi_asr_model_loaded", extra={
                    "model_path": hindi_model_path,
                    "device": device,
                    "compute_type": compute_type
                })
            
            # Load multilingual model if path provided
            if multilingual_model_path:
                logger.info("loading_multilingual_asr_model", extra={
                    "model_path": multilingual_model_path,
                    "device": device,
                    "compute_type": "float16"  # Use float16 for this model as specified
                })
                
                # This model was trained with 128 mel bins
                # The preprocessor_config.json in the model directory configures this automatically
                self._multilingual_init_model = WhisperModel(
                    multilingual_model_path, 
                    device=device, 
                    compute_type="float16",  # FP16 model
                    num_workers=2, 
                    cpu_threads=4
                )
                
                self._multilingual_model = BatchedInferencePipeline(
                    self._multilingual_init_model,
                )
                
                # Store multilingual languages
                if multilingual_languages:
                    self._multilingual_languages = set(multilingual_languages)
                
                logger.info("multilingual_asr_model_loaded", extra={
                    "model_path": multilingual_model_path,
                    "supported_languages": list(self._multilingual_languages),
                    "device": device,
                    "n_mels": self._multilingual_init_model.model.n_mels
                })
            
            self.allowed_languages = self._load_whisper_languages()
        else:
            self.allowed_languages = self._load_whisper_languages()
    
    @property
    def model(self):
        """Get Whisper model instance."""
        return self._model
    
    def _get_model_for_language(self, language: Optional[str]):
        """
        Get the appropriate model for the given language.
        
        Model Selection Hierarchy:
        1. Multilingual FP16 model → For 7 specific languages (en, ja, zh, ko, hi, it, tl)
        2. Hindi-specific model → Backup for Hindi if not using multilingual
        3. Default model (multilingual-ct2-v2) → For all other languages
        
        Args:
            language: ISO language code
        
        Returns:
            Tuple of (model, model_name) to use for transcription
        """
        # Priority 1: Use multilingual FP16 model for 7 specified languages
        if language in self._multilingual_languages and self._multilingual_model is not None:
            logger.info("using_multilingual_model", extra={
                "language": language,
                "model": "whisper_multilingual_model_fp16",
                "n_mels": 128
            })
            return self._multilingual_model, "multilingual_fp16_model"
        
        # Priority 2: Use Hindi-specific model as backup (if not using multilingual)
        if language == "hi" and self._hindi_model is not None and language not in self._multilingual_languages:
            logger.info("using_hindi_model", extra={
                "language": language,
                "model": "whisper-hinglish-v3-turbo-merged-v2-ct2"
            })
            return self._hindi_model, "hindi_model"
        
        # Priority 3: Use default model (multilingual-ct2-v2) for all other languages
        logger.info("using_default_model", extra={
            "language": language,
            "model": "multilingual-ct2-v2"
        })
        return self._model, "default_model"
    
    def transcribe(self, audio_array: np.ndarray, language: Optional[str] = None,
                   task: str = "transcribe", beam_size: int = 3,
                   condition_on_previous_text: bool = False,
                   apply_postprocessing: bool = True) -> Dict:
        """
        Transcribe audio from numpy array with optional post-processing.
        
        Args:
            audio_array: Audio data as numpy array (1D or 2D, float32, normalized to [-1, 1])
            language: ISO language code (e.g., "ja", "en", "hi") - must be in allowed list
            task: "transcribe" or "translate"
            beam_size: Beam size for decoding (default: 3)
            condition_on_previous_text: Whether to condition on previous text
            apply_postprocessing: Whether to apply term replacement post-processing
        
        Returns:
            Dict with keys:
                - text: Full transcribed text (post-processed if enabled)
                - language: Detected language code
                - language_probability: Language detection confidence
                - segments: List of segment dicts with start, end, text (post-processed if enabled)
        """
        # Validate language if provided
        if language and language not in self.allowed_languages:
            raise ValueError(f"Language '{language}' not supported by Whisper model. "
                           f"Allowed languages: {list(self.allowed_languages.keys())}")
        
        # Select appropriate model based on language
        model, model_name = self._get_model_for_language(language)
        
        logger.debug("asr_transcription_start", extra={
            "language": language,
            "task": task,
            "beam_size": beam_size,
            "audio_shape": audio_array.shape,
            "audio_dtype": str(audio_array.dtype),
            "model_used": model_name,
            "postprocessing_enabled": apply_postprocessing
        })
        
        # Transcribe
        segments, info = model.transcribe(
            audio_array,
            beam_size=beam_size,
            language=language,
            task=task,
            temperature=0,
            best_of=2,
            without_timestamps=True,    # critical for speed
            vad_filter=False,
            condition_on_previous_text=condition_on_previous_text
        )
        
        # Process segments with memory optimization
        segment_list = []
        text_parts = []  # Use list for efficient string building
        
        try:
            for i, segment in enumerate(segments):
                # Limit segments to prevent memory issues with very long audio
                if i >= self.MAX_SEGMENTS:
                    logger.warning("asr_segment_limit_reached", extra={
                        "max_segments": self.MAX_SEGMENTS,
                        "language": info.language
                    })
                    break
                
                # Apply post-processing to segment text if enabled
                segment_text = segment.text
                if apply_postprocessing:
                    segment_text = simple_postprocess(segment_text)
                
                segment_dict = {
                    "start": segment.start,
                    "end": segment.end,
                    "text": segment_text
                }
                segment_list.append(segment_dict)
                text_parts.append(segment_text)
                
                # Periodic cleanup for very long audio
                if i % 100 == 0 and i > 0:
                    gc.collect()
        
        finally:
            # Ensure generator is properly closed
            segments = None
        
        # Efficient string concatenation using join
        full_text = "".join(text_parts).strip()
        text_parts = None  # Free memory
        
        result = {
            "text": full_text,
            "language": info.language,
            "language_probability": info.language_probability,
            "segments": segment_list
        }
        
        logger.debug("asr_transcription_complete", extra={
            "detected_language": info.language,
            "language_probability": info.language_probability,
            "num_segments": len(segment_list),
            "transcription_length": len(full_text),
            "model_used": model_name,
            "postprocessing_applied": apply_postprocessing
        })
        
        # Force garbage collection after transcription
        gc.collect()
        
        return result
    
    def detect_language(self, audio_array: np.ndarray) -> str:
        """
        Detect language from audio array.
        
        Args:
            audio_array: Audio data as numpy array
        
        Returns:
            ISO language code (e.g., "ja", "en")
        """
        segments, info = self._model.transcribe(audio_array, beam_size=1)
        
        # Close generator immediately
        segments = None
        gc.collect()
        
        return info.language
    
    def _load_whisper_languages(self) -> Dict[str, str]:
        """
        Load allowed Whisper language codes.
        Reference: translation-poc/whisper_map.txt
        
        Returns:
            Dict mapping ISO codes to language names
        """
        return {
            "en": "english", "zh": "chinese", "de": "german", "es": "spanish",
            "ru": "russian", "ko": "korean", "fr": "french", "ja": "japanese",
            "pt": "portuguese", "tr": "turkish", "pl": "polish", "ca": "catalan",
            "nl": "dutch", "ar": "arabic", "sv": "swedish", "it": "italian",
            "id": "indonesian", "hi": "hindi", "fi": "finnish", "vi": "vietnamese",
            "he": "hebrew", "uk": "ukrainian", "el": "greek", "ms": "malay",
            "cs": "czech", "ro": "romanian", "da": "danish", "hu": "hungarian",
            "ta": "tamil", "no": "norwegian", "th": "thai", "ur": "urdu",
            "hr": "croatian", "bg": "bulgarian", "lt": "lithuanian", "la": "latin",
            "mi": "maori", "ml": "malayalam", "cy": "welsh", "sk": "slovak",
            "te": "telugu", "fa": "persian", "lv": "latvian", "bn": "bengali",
            "sr": "serbian", "az": "azerbaijani", "sl": "slovenian", "kn": "kannada",
            "et": "estonian", "mk": "macedonian", "br": "breton", "eu": "basque",
            "is": "icelandic", "hy": "armenian", "ne": "nepali", "mn": "mongolian",
            "bs": "bosnian", "kk": "kazakh", "sq": "albanian", "sw": "swahili",
            "gl": "galician", "mr": "marathi", "pa": "punjabi", "si": "sinhala",
            "km": "khmer", "sn": "shona", "yo": "yoruba", "so": "somali",
            "af": "afrikaans", "oc": "occitan", "ka": "georgian", "be": "belarusian",
            "tg": "tajik", "sd": "sindhi", "gu": "gujarati", "am": "amharic",
            "yi": "yiddish", "lo": "lao", "uz": "uzbek", "fo": "faroese",
            "ht": "haitian creole", "ps": "pashto", "tk": "turkmen", "nn": "nynorsk",
            "mt": "maltese", "sa": "sanskrit", "lb": "luxembourgish", "my": "myanmar",
            "bo": "tibetan", "tl": "tagalog", "mg": "malagasy", "as": "assamese",
            "tt": "tatar", "haw": "hawaiian", "ln": "lingala", "ha": "hausa",
            "ba": "bashkir", "jw": "javanese", "su": "sundanese", "yue": "cantonese"
        }
    
    def is_language_supported(self, language_code: str) -> bool:
        """
        Check if language code is supported by Whisper model.
        
        Args:
            language_code: ISO language code
        
        Returns:
            True if supported, False otherwise
        """
        return language_code.lower() in self.allowed_languages

