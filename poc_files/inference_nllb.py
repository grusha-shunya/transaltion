import time
import ctranslate2
from transformers import AutoTokenizer
import os

# Configuration
MODEL_PATH = "/home/ubuntu/ASR-Translation-TTS/models/ct2_nllb_600m_int8"
TOKENIZER_NAME = "facebook/nllb-200-distilled-600M"
DEVICE = "cuda"  # Change to "cpu" if no GPU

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
        print(f"  [PostProcess] {', '.join(replacements_made[:5])}{'...' if len(replacements_made) > 5 else ''}", flush=True)
    
    return result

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
        Translate text from source language to target language with post-processing.
        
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
        
        # 2. Calculate dynamic max_decoding_length based on input
        # Use 2x input length as safety margin (some languages expand/contract)
        # Minimum: 512 tokens, Maximum: 2048 tokens
        input_length = len(source_tokens)
        dynamic_max_length = max(512, min(input_length * 2, 2048))
        
        # 3. Translate
        # NLLB expects the target language token as prefix
        target_prefix = [[tgt_lang]]
        
        results = self.translator.translate_batch(
            [source_tokens], 
            target_prefix=target_prefix,
            beam_size=1,                 # Greedy search for speed (<100ms target)
            repetition_penalty=1.0,      
            no_repeat_ngram_size=0,      
            max_decoding_length=dynamic_max_length,  # Dynamic based on input length
            return_scores=False
        )
        
        # 4. Detokenize
        target_tokens = results[0].hypotheses[0]
        output_text = self.tokenizer.decode(
            self.tokenizer.convert_tokens_to_ids(target_tokens), 
            skip_special_tokens=True
        )
        
        # 5. Apply post-processing to standardize terms
        output_text = simple_postprocess(output_text)
        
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

