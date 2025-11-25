"""
ASR Service Module.
Provides Whisper-based automatic speech recognition.
"""

import numpy as np
import gc
from typing import Dict, Optional
from faster_whisper import WhisperModel, BatchedInferencePipeline
import logging

logger = logging.getLogger(__name__)


class ASRService:
    """ASR service using faster-whisper."""
    
    _instance = None
    _init_model = None
    _model = None
    _hindi_init_model = None
    _hindi_model = None
    MAX_SEGMENTS = 1000  # Limit segments to prevent memory issues with very long audio
    
    def __new__(cls, model_path: str = None, hindi_model_path: str = None, device: str = "cuda", compute_type: str = "float16"):
        """Singleton pattern to ensure model is loaded only once."""
        if cls._instance is None:
            cls._instance = super(ASRService, cls).__new__(cls)
        return cls._instance
    
    def __init__(self, model_path: str = None, hindi_model_path: str = None, device: str = "cuda", compute_type: str = "int8_float16"):
        """
        Initialize ASR service with Whisper models.
        
        Args:
            model_path: Path to CTranslate2 Whisper model (default model)
            hindi_model_path: Path to Hindi-specific Whisper model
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
        
        Args:
            language: ISO language code
        
        Returns:
            Tuple of (model, model_name) to use for transcription
        """
        # Use Hindi-specific model for Hindi language
        if language == "hi" and self._hindi_model is not None:
            logger.info("using_hindi_model", extra={
                "language": language,
                "model": "whisper-hinglish-v3-turbo-merged-v2-ct2"
            })
            return self._hindi_model, "hindi_model"
        
        # Use default model for all other languages
        return self._model, "default_model"
    
    def transcribe(self, audio_array: np.ndarray, language: Optional[str] = None,
                   task: str = "transcribe", beam_size: int = 3,
                   condition_on_previous_text: bool = False) -> Dict:
        """
        Transcribe audio from numpy array.
        
        Args:
            audio_array: Audio data as numpy array (1D or 2D, float32, normalized to [-1, 1])
            language: ISO language code (e.g., "ja", "en", "hi") - must be in allowed list
            task: "transcribe" or "translate"
            beam_size: Beam size for decoding (default: 5)
            condition_on_previous_text: Whether to condition on previous text
        
        Returns:
            Dict with keys:
                - text: Full transcribed text
                - language: Detected language code
                - language_probability: Language detection confidence
                - segments: List of segment dicts with start, end, text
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
            "model_used": model_name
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
                
                segment_dict = {
                    "start": segment.start,
                    "end": segment.end,
                    "text": segment.text
                }
                segment_list.append(segment_dict)
                text_parts.append(segment.text)
                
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
            "transcription_length": len(full_text)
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

