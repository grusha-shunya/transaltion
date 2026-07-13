import time
import ctranslate2
from transformers import AutoTokenizer
import os
import re

# Configuration — NLLB v4 multilingual CT2 INT8
MODEL_PATH = "/home/grusha/nllb-v4-multilang-ct2-int8"
TOKENIZER_NAME = MODEL_PATH
DEVICE = "cuda"  # Change to "cpu" if no GPU

# Supported languages (17):
# English (eng_Latn), Chinese Simplified (zho_Hans), French (fra_Latn),
# Portuguese (por_Latn), Korean (kor_Hang), Vietnamese (vie_Latn),
# Hindi (hin_Deva), Thai (tha_Thai), Indonesian (ind_Latn), Tamil (tam_Taml),
# Urdu (urd_Arab), Nepali (npi_Deva), Uzbek (uzn_Latn), Mongolian (khk_Cyrl),
# Sinhalese (sin_Sinh), Burmese (mya_Mymr), Japanese (jpn_Jpan)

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
        """Translate text from source language to target language with post-processing."""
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
        
        # 3. Translate with optimized settings
        target_prefix = [[tgt_lang]]
        
        results = self.translator.translate_batch(
            [source_tokens], 
            target_prefix=target_prefix,
            beam_size=2,                 # Beam=2 for better quality (minimal latency hit)
            repetition_penalty=1.1,      # Light penalty
            no_repeat_ngram_size=0,      # Disable for short text (avoids cutting content)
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
    
    def translate_batch(self, texts, src_lang, tgt_lang):
        """Translate multiple texts in a single batch for efficiency with post-processing."""
        start_time = time.time()
        
        # 1. Tokenize all texts
        self.tokenizer.src_lang = src_lang
        all_source_tokens = []
        for text in texts:
            input_ids = self.tokenizer.encode(text)
            source_tokens = self.tokenizer.convert_ids_to_tokens(input_ids)
            all_source_tokens.append(source_tokens)
        
        # 2. Calculate dynamic max_decoding_length based on longest input
        # Use 2x max input length as safety margin
        # Minimum: 512 tokens, Maximum: 2048 tokens
        max_input_length = max(len(tokens) for tokens in all_source_tokens)
        dynamic_max_length = max(512, min(max_input_length * 2, 2048))
        
        # 3. Batch translate
        target_prefixes = [[tgt_lang]] * len(texts)
        
        results = self.translator.translate_batch(
            all_source_tokens, 
            target_prefix=target_prefixes,
            beam_size=2,
            repetition_penalty=1.1,
            max_decoding_length=dynamic_max_length,  # Dynamic based on input length
            return_scores=False
        )
        
        # 4. Detokenize all and apply post-processing
        translations = []
        for result in results:
            target_tokens = result.hypotheses[0]
            output_text = self.tokenizer.decode(
                self.tokenizer.convert_tokens_to_ids(target_tokens), 
                skip_special_tokens=True
            )
            # Apply post-processing to each translation
            output_text = simple_postprocess(output_text)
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

    # Test examples with different languages
    print("="*80)
    print("NLLB v4 MULTILINGUAL TRANSLATION (17 LANGUAGES)")
    print(f"Model: {MODEL_PATH}")
    print(f"{len(TERM_REPLACEMENTS)} term patterns loaded for post-processing")
    print("="*80)

    # Example 1: Hindi poem to English
    input_text = """लाला जी ने केला खाया, केला खाकर रंग पिचकाया।
मुंह पिचकाकर तोल फुलाई, तोल फुलाकर ली अंगडाई।
घर जाने को कदम बढ़ाया, कदम के नीचे छिलका आया।
लाला जी तो गिरे, हाय राम! हाय राम! हाय राम"""

    source_language = "hin_Deva"  # Hindi
    target_language = "eng_Latn"  # English

    print(f"\n[Example 1: Hindi → English]")
    print(f"Input (Hindi):\n{input_text}\n")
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

    # Example 2: Test Rakuten-specific terminology (Japanese → English)
    print("\n" + "="*80)
    print("[Example 2: Rakuten Terminology Test - Japanese → English]")
    print("="*80)

    rakuten_tests = [
        "楽天最強プランについて教えてください。",
        "楽天リンクを使って電話をかけます。",
        "新宿の楽天モバイルショップに行きます。",
    ]

    for i, text in enumerate(rakuten_tests, 1):
        print(f"\nTest {i}: {text}")
        translation, latency = translator.translate(text, "jpn_Jpan", "eng_Latn")
        print(f"   → {translation} ({latency*1000:.1f}ms)")

    # Example 3: Test all 17 supported languages → English
    print("\n" + "="*80)
    print("[Example 3: All 17 Languages → English]")
    print("="*80)

    multilingual_tests = [
        ("eng_Latn", "Hello, how are you today?"),
        ("zho_Hans", "你好，今天你好吗？"),
        ("fra_Latn", "Bonjour, comment allez-vous aujourd'hui?"),
        ("por_Latn", "Olá, como você está hoje?"),
        ("kor_Hang", "안녕하세요, 오늘 기분이 어떠세요?"),
        ("vie_Latn", "Xin chào, hôm nay bạn có khỏe không?"),
        ("hin_Deva", "नमस्ते, आज आप कैसे हैं?"),
        ("tha_Thai", "สวัสดีครับ วันนี้คุณเป็นอย่างไรบ้าง?"),
        ("ind_Latn", "Halo, apa kabar hari ini?"),
        ("tam_Taml", "வணக்கம், இன்று நீங்கள் எப்படி இருக்கிறீர்கள்?"),
        ("urd_Arab", "السلام علیکم، آج آپ کیسے ہیں؟"),
        ("npi_Deva", "नमस्ते, आज तपाईं कस्तो हुनुहुन्छ?"),
        ("uzn_Latn", "Salom, bugun qandaysiz?"),
        ("khk_Cyrl", "Сайн байна уу, өнөөдөр та яаж байна?"),
        ("sin_Sinh", "ආයුබෝවන්, අද ඔබට කෙසේද?"),
        ("mya_Mymr", "မင်္ဂလာပါ၊ ဒီနေ့ကျန်းမာရဲ့လား?"),
        ("jpn_Jpan", "こんにちは、今日はお元気ですか？"),
    ]

    for src_lang, text in multilingual_tests:
        tgt_lang = "eng_Latn" if src_lang != "eng_Latn" else "jpn_Jpan"
        print(f"\n[{src_lang} → {tgt_lang}]")
        print(f"  Input:  {text}")
        translation, latency = translator.translate(text, src_lang, tgt_lang)
        print(f"  Output: {translation} ({latency*1000:.1f}ms)")

    print("\n" + "="*80)

if __name__ == "__main__":
    main()




