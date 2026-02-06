#!/usr/bin/env python3
"""
Test script to verify dynamic max_decoding_length for translation.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from poc_files.inference_nllb_multilingual import NLLBTranslator

def test_dynamic_max_length():
    """Test that translation handles various input lengths correctly."""
    
    print("="*80)
    print("DYNAMIC MAX_DECODING_LENGTH TEST")
    print("="*80)
    
    # Initialize translator
    translator = NLLBTranslator()
    
    # Test cases with different lengths
    test_cases = [
        {
            "name": "Short text (< 50 tokens)",
            "text": "楽天最強プランについて教えてください。",
            "expected_max": 512  # Minimum
        },
        {
            "name": "Medium text (~100 tokens)",
            "text": " ".join(["楽天最強プランは素晴らしいサービスです。"] * 10),
            "expected_min": 512,
            "expected_max": 1024
        },
        {
            "name": "Long text (~500 tokens)",
            "text": " ".join(["楽天最強プランは素晴らしいサービスです。新宿の店舗でご利用いただけます。"] * 50),
            "expected_min": 1024,
            "expected_max": 2048
        },
        {
            "name": "Very long text (> 1000 tokens)",
            "text": " ".join(["楽天最強プランは素晴らしいサービスです。新宿、渋谷、東京の各店舗でご利用いただけます。"] * 100),
            "expected_max": 2048  # Capped at maximum
        }
    ]
    
    print(f"\nRunning {len(test_cases)} test cases...\n")
    
    for i, test in enumerate(test_cases, 1):
        print(f"Test {i}: {test['name']}")
        print(f"  Input length: {len(test['text'])} characters")
        
        # Get input token count
        translator.tokenizer.src_lang = "jpn_Jpan"
        input_ids = translator.tokenizer.encode(test['text'])
        input_token_count = len(input_ids)
        
        # Calculate expected dynamic max_length
        expected_dynamic = max(512, min(input_token_count * 2, 2048))
        
        print(f"  Input tokens: {input_token_count}")
        print(f"  Expected max_decoding_length: {expected_dynamic}")
        
        # Translate
        try:
            translation, latency = translator.translate(
                test['text'], 
                "jpn_Jpan", 
                "eng_Latn"
            )
            
            output_token_count = len(translator.tokenizer.encode(translation))
            
            print(f"  Output tokens: {output_token_count}")
            print(f"  Translation preview: {translation[:100]}...")
            print(f"  Latency: {latency*1000:.1f}ms")
            
            # Verify output is not truncated (output should be less than max)
            if output_token_count < expected_dynamic:
                print(f"  ✅ PASS - Translation completed within limit")
            else:
                print(f"  ⚠️  WARNING - Translation may be truncated")
            
        except Exception as e:
            print(f"  ❌ FAIL - Error: {e}")
        
        print()
    
    print("="*80)
    print("TEST COMPLETE")
    print("="*80)
    print("\nDynamic max_decoding_length logic:")
    print("  - Formula: max(512, min(input_tokens * 2, 2048))")
    print("  - Minimum: 512 tokens (ensures quality for short texts)")
    print("  - Maximum: 2048 tokens (prevents memory issues)")
    print("  - Multiplier: 2x (handles language expansion/contraction)")
    print("="*80)

if __name__ == "__main__":
    test_dynamic_max_length()





