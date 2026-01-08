import time
import ctranslate2
from transformers import AutoTokenizer
import os
import re

# Configuration
MODEL_PATH = "/home/ubuntu/ASR-Translation-TTS/models/nllb-merged-multilingual-ct2-int8"
TOKENIZER_NAME = "facebook/nllb-200-distilled-1.3B"
DEVICE = "cuda"  # Change to "cpu" if no GPU

class NLLBTranslator:
    def __init__(self, model_path=MODEL_PATH, tokenizer_name=TOKENIZER_NAME, device=DEVICE):
        if not os.path.exists(model_path):
            raise FileNotFoundError(f"Model not found at {model_path}")
            
        print(f"Loading model from {model_path}...")
        self.translator = ctranslate2.Translator(
            model_path, 
            device=device,
            compute_type="int8",
            inter_threads=2,   # Parallel batch processing
            intra_threads=4    # Parallel ops within batch
        )
        self.tokenizer = AutoTokenizer.from_pretrained(tokenizer_name)
        
        # Warmup for consistent latency
        self._warmup()
    
    def _warmup(self):
        """Warmup the model with a dummy translation"""
        self.tokenizer.src_lang = "eng_Latn"
        dummy = self.tokenizer.convert_ids_to_tokens(self.tokenizer.encode("Hello"))
        self.translator.translate_batch([dummy], target_prefix=[["hin_Deva"]], beam_size=1)

    def translate(self, text, src_lang, tgt_lang):
        """Translate text from source language to target language."""
        start_time = time.time()
        
        # 1. Tokenize
        self.tokenizer.src_lang = src_lang
        input_ids = self.tokenizer.encode(text)
        source_tokens = self.tokenizer.convert_ids_to_tokens(input_ids)
        
        # 2. Translate with optimized settings
        target_prefix = [[tgt_lang]]
        
        results = self.translator.translate_batch(
            [source_tokens], 
            target_prefix=target_prefix,
            beam_size=2,                 # Beam=2 for better quality (minimal latency hit)
            repetition_penalty=1.1,      # Light penalty
            no_repeat_ngram_size=0,      # Disable for short text (avoids cutting content)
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
    
    def translate_batch(self, texts, src_lang, tgt_lang):
        """Translate multiple texts in a single batch for efficiency."""
        start_time = time.time()
        
        # 1. Tokenize all texts
        self.tokenizer.src_lang = src_lang
        all_source_tokens = []
        for text in texts:
            input_ids = self.tokenizer.encode(text)
            source_tokens = self.tokenizer.convert_ids_to_tokens(input_ids)
            all_source_tokens.append(source_tokens)
        
        # 2. Batch translate
        target_prefixes = [[tgt_lang]] * len(texts)
        
        results = self.translator.translate_batch(
            all_source_tokens, 
            target_prefix=target_prefixes,
            beam_size=2,
            repetition_penalty=1.1,
            max_decoding_length=512,     # Increased to handle longer sentences
            return_scores=False
        )
        
        # 3. Detokenize all
        translations = []
        for result in results:
            target_tokens = result.hypotheses[0]
            output_text = self.tokenizer.decode(
                self.tokenizer.convert_tokens_to_ids(target_tokens), 
                skip_special_tokens=True
            )
            translations.append(output_text)
        
        latency = time.time() - start_time
        return translations, latency


def chunk_by_line(text):
    """
    Split text by lines/verses for poetry. Each line is a chunk.
    This ensures no content is skipped.
    """
    # Split by newlines and sentence-ending punctuation
    lines = re.split(r'\n+', text)
    chunks = []
    for line in lines:
        line = line.strip()
        if line:
            chunks.append(line)
    return chunks

def main():
    # Initialize translator (includes warmup)
    translator = NLLBTranslator()
    
    # Hindi poem to translate
    input_text = """लाला जी ने केला खाया, केला खाकर रंग पिचकाया।
मुंह पिचकाकर तोल फुलाई, तोल फुलाकर ली अंगडाई।
घर जाने को कदम बढ़ाया, कदम के नीचे छिलका आया।
लाला जी तो गिरे, हाय राम! हाय राम! हाय राम"""
    
    source_language = "hin_Deva"  # Hindi
    target_language = "eng_Latn"  # English

    print("="*80)
    print("HINDI TO ENGLISH TRANSLATION (Optimized)")
    print("="*80)
    print(f"\nInput (Hindi):\n{input_text}\n")
    print("="*80)
    
    # Method 1: Line-by-line chunking (for accuracy)
    print("\n[Method 1: Line-by-Line Translation]\n")
    chunks = chunk_by_line(input_text)
    
    all_translations = []
    total_latency = 0
    
    for i, chunk in enumerate(chunks, 1):
        print(f"Line {i}: {chunk}")
        translation, latency = translator.translate(chunk, source_language, target_language)
        print(f"   → {translation} ({latency*1000:.1f}ms)")
        all_translations.append(translation)
        total_latency += latency
    
    complete_translation = "\n".join(all_translations)
    
    print("\n" + "="*80)
    print("COMPLETE TRANSLATION (Line-by-Line):")
    print("="*80)
    print(complete_translation)
    print(f"\nTotal Latency: {total_latency*1000:.2f}ms")
    print(f"Avg per line: {total_latency*1000/len(chunks):.2f}ms")
    
    # Method 2: Batch translation (for speed)
    print("\n" + "="*80)
    print("[Method 2: Batch Translation - All lines at once]")
    print("="*80)
    
    batch_translations, batch_latency = translator.translate_batch(chunks, source_language, target_language)
    batch_result = "\n".join(batch_translations)
    
    print(batch_result)
    print(f"\nBatch Latency: {batch_latency*1000:.2f}ms (for {len(chunks)} lines)")
    print("="*80)

if __name__ == "__main__":
    main()




