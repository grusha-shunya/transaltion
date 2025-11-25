import time
import ctranslate2
from transformers import AutoTokenizer
import os

# Configuration
MODEL_PATH = "/home/ubuntu/ASR-Translation-TTS/models/ct2_nllb_600m_int8"
TOKENIZER_NAME = "facebook/nllb-200-distilled-600M"
DEVICE = "cuda"  # Change to "cpu" if no GPU

class NLLBTranslator:
    def __init__(self, model_path=MODEL_PATH, tokenizer_name=TOKENIZER_NAME, device=DEVICE):
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Model not found at {model_path}")
            
        print(f"Loading model from {model_path}...")
        self.translator = ctranslate2.Translator(
            model_path, 
            device=device,
            compute_type="int8"  # Optimized for speed
        )
        self.tokenizer = AutoTokenizer.from_pretrained(tokenizer_name)

    def translate(self, text, src_lang, tgt_lang):
        """
        Translate text from source language to target language.
        
        Args:
            text (str): Input text to translate
            src_lang (str): Source language code (e.g., 'hin_Deva', 'kan_Knda')
            tgt_lang (str): Target language code (e.g., 'eng_Latn')
            
        Returns:
            tuple: (translated_text, latency_in_seconds)
        """
        start_time = time.time()
        
        # 1. Tokenize
        self.tokenizer.src_lang = src_lang
        input_ids = self.tokenizer.encode(text)
        source_tokens = self.tokenizer.convert_ids_to_tokens(input_ids)
        
        # 2. Translate
        # NLLB expects the target language token as prefix
        target_prefix = [[tgt_lang]]
        
        results = self.translator.translate_batch(
            [source_tokens], 
            target_prefix=target_prefix,
            beam_size=1,                 # Greedy search for speed (<100ms target)
            repetition_penalty=1.0,      
            no_repeat_ngram_size=0,      
            max_decoding_length=512,     # Increased to handle longer sentences
            return_scores=False
        )
        
        # 3. Detokenize
        target_tokens = results[0].hypotheses[0]
        output_text = self.tokenizer.decode(
            self.tokenizer.convert_tokens_to_ids(target_tokens), 
            skip_special_tokens=True
        )
        
        latency = time.time() - start_time
        return output_text, latency

def main():
    # Initialize translator
    translator = NLLBTranslator()
    
    # INPUTS (Empty as requested)
    # input_text = "はいぼくは朝は卵豆腐とあとサラダ" 
    input_text = "僕は朝は卵豆腐とあとサラダ" 
    source_language = "jpn_Jpan" # e.g. 'hin_Deva'
    target_language = "eng_Latn" # e.g. 'eng_Latn'
    
    if not input_text:
        print("Please provide input text and language codes in the script.")
        return

    print(f"Input: {input_text}")
    translation, latency = translator.translate(input_text, source_language, target_language)
    
    print(f"Translation: {translation}")
    print(f"Latency: {latency*1000:.2f}ms")

if __name__ == "__main__":
    main()

