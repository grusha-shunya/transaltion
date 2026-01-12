"""
Translation Service Module.
Wraps NLLB translation functionality.
"""

import time
import logging
from typing import Tuple, List
import sys
import os
from pathlib import Path

# Add parent directory to path to import inference_nllb
parent_dir = Path(__file__).parent.parent
sys.path.insert(0, str(parent_dir))
from poc_files.inference_nllb_multilingual import NLLBTranslator

logger = logging.getLogger(__name__)


class TranslationService:
    """Translation service using NLLB."""
    
    _instance = None
    _translator = None
    
    def __new__(cls, model_path: str = None, tokenizer_name: str = None, device: str = "cuda"):
        """Singleton pattern to ensure model is loaded only once."""
        if cls._instance is None:
            cls._instance = super(TranslationService, cls).__new__(cls)
        return cls._instance
    
    def __init__(self, model_path: str = None, tokenizer_name: str = None, device: str = "cuda"):
        """
        Initialize translation service.
        
        Args:
            model_path: Path to NLLB CTranslate2 model
            tokenizer_name: HuggingFace tokenizer name
            device: "cuda" or "cpu"
        """
        if self._translator is None:
            if model_path is None:
                model_path = "/home/uwcuser/facebook_seamless/ct2_nllb_600m_int8"
            if tokenizer_name is None:
                tokenizer_name = "facebook/nllb-200-distilled-600M"
            
            logger.info("loading_translation_model", extra={
                "model_path": model_path,
                "tokenizer_name": tokenizer_name,
                "device": device
            })
            
            self._translator = NLLBTranslator(
                model_path=model_path,
                tokenizer_name=tokenizer_name,
                device=device
            )
            
            logger.info("translation_model_loaded", extra={
                "model_path": model_path,
                "device": device
            })
    
    @property
    def translator(self):
        """Get NLLB translator instance."""
        return self._translator
    
    def translate(self, text: str, src_lang: str, tgt_lang: str) -> Tuple[str, float]:
        """
        Translate text from source language to target language.
        
        Args:
            text: Input text to translate
            src_lang: Source language code in NLLB format (e.g., 'jpn_Jpan', 'hin_Deva')
            tgt_lang: Target language code in NLLB format (e.g., 'eng_Latn')
        
        Returns:
            Tuple of (translated_text, latency_in_seconds)
        """
        logger.info("translation_start", extra={
            "src_lang": src_lang,
            "tgt_lang": tgt_lang,
            "input_length": len(text)
        })
        
        start_time = time.time()
        translated_text, latency = self._translator.translate(text, src_lang, tgt_lang)
        translation_time = time.time() - start_time
        
        logger.info("translation_complete", extra={
            "src_lang": src_lang,
            "tgt_lang": tgt_lang,
            "input_length": len(text),
            "output_length": len(translated_text),
            "processing_time_ms": translation_time * 1000,
            "latency_ms": latency * 1000
        })
        
        return translated_text, latency
    
    def translate_batch(self, texts: List[str], src_lang: str, tgt_lang: str) -> List[Tuple[str, float]]:
        """
        Translate multiple texts from source language to target language.
        
        Args:
            texts: List of input texts to translate
            src_lang: Source language code in NLLB format
            tgt_lang: Target language code in NLLB format
        
        Returns:
            List of tuples (translated_text, latency_in_seconds)
        """
        logger.info("translation_batch_start", extra={
            "src_lang": src_lang,
            "tgt_lang": tgt_lang,
            "batch_size": len(texts)
        })
        
        results = []
        for text in texts:
            result = self.translate(text, src_lang, tgt_lang)
            results.append(result)
        
        logger.info("translation_batch_complete", extra={
            "src_lang": src_lang,
            "tgt_lang": tgt_lang,
            "batch_size": len(texts)
        })
        
        return results

