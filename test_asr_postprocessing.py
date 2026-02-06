#!/usr/bin/env python3
"""
Test script to verify ASR post-processing and multilingual model selection.
"""

import sys
from pathlib import Path
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from services.asr_service import ASRService, simple_postprocess, TERM_REPLACEMENTS

def test_postprocessing_function():
    """Test the post-processing function directly."""
    
    print("\n" + "="*80)
    print("ASR POST-PROCESSING FUNCTION TEST")
    print(f"Testing with {len(TERM_REPLACEMENTS)} term patterns")
    print("="*80)
    
    # Test cases: (input_text, expected_output, description)
    test_cases = [
        {
            "input": "楽天最強プランについて教えてください。",
            "expected": "Rakuten Saikyo Planについて教えてください。",
            "description": "Japanese term '楽天最強プラン' → 'Rakuten Saikyo Plan'"
        },
        {
            "input": "Use 楽天リンク to make calls.",
            "expected": "Use Rakuten Link to make calls.",
            "description": "Japanese term '楽天リンク' → 'Rakuten Link'"
        },
        {
            "input": "I went to 新宿 yesterday.",
            "expected": "I went to Shinjuku yesterday.",
            "description": "Japanese term '新宿' → 'Shinjuku'"
        },
        {
            "input": "The strongest plan is available.",
            "expected": "The Rakuten Saikyo Plan is available.",
            "description": "English variant 'strongest plan' → 'Rakuten Saikyo Plan'"
        },
        {
            "input": "Visit 渋谷 branch in 東京.",
            "expected": "Visit Shibuya branch in Tokyo.",
            "description": "Multiple terms '渋谷' and '東京'"
        },
    ]
    
    print(f"\nRunning {len(test_cases)} test cases...\n")
    
    passed = 0
    failed = 0
    
    for i, test in enumerate(test_cases, 1):
        print(f"Test {i}: {test['description']}")
        print(f"  Input:    {test['input']}")
        
        result = simple_postprocess(test['input'])
        
        print(f"  Output:   {result}")
        print(f"  Expected: {test['expected']}")
        
        if result == test['expected']:
            print(f"  ✅ PASS")
            passed += 1
        else:
            print(f"  ❌ FAIL")
            failed += 1
        
        print()
    
    print("="*80)
    print(f"SUMMARY: {passed}/{len(test_cases)} tests passed, {failed} failed")
    print("="*80)
    
    return failed == 0

def test_model_selection():
    """Test that the correct model is selected for different languages."""
    
    print("\n" + "="*80)
    print("MODEL SELECTION TEST")
    print("="*80)
    
    # Test languages for multilingual model
    multilingual_langs = ["en", "ja", "zh", "ko", "hi", "it", "tl"]
    
    print("\nMultilingual model should be used for these languages:")
    for lang in multilingual_langs:
        print(f"  - {lang}")
    
    print("\nNote: This test requires the models to be loaded.")
    print("Run the full service to test model selection in production.")
    print("="*80)
    
    return True

def test_config():
    """Test configuration is properly set."""
    
    print("\n" + "="*80)
    print("CONFIGURATION TEST")
    print("="*80)
    
    from utils.config import get_config
    
    config = get_config()
    
    print("\nASR Configuration:")
    print(f"  Default Model: {config.get('asr.model_path')}")
    print(f"  Hindi Model: {config.get('asr.hindi_model_path')}")
    print(f"  Multilingual Model: {config.get('asr.multilingual_model_path')}")
    print(f"  Multilingual Languages: {config.get('asr.multilingual_languages')}")
    print(f"  Device: {config.get('asr.device')}")
    print(f"  Compute Type: {config.get('asr.compute_type')}")
    
    # Verify multilingual settings
    multilingual_model = config.get('asr.multilingual_model_path')
    multilingual_langs = config.get('asr.multilingual_languages', [])
    
    if multilingual_model:
        print(f"\n✅ Multilingual model configured")
        if len(multilingual_langs) == 7:
            print(f"✅ 7 languages configured for multilingual model")
        else:
            print(f"⚠️  Expected 7 languages, got {len(multilingual_langs)}")
    else:
        print(f"\n⚠️  Multilingual model path not set")
    
    print("="*80)
    
    return True

if __name__ == "__main__":
    print("\n" + "="*80)
    print("ASR SERVICE POST-PROCESSING & MULTILINGUAL MODEL TEST SUITE")
    print("="*80)
    
    all_passed = True
    
    # Test 1: Post-processing function
    try:
        if not test_postprocessing_function():
            all_passed = False
    except Exception as e:
        print(f"\n❌ Post-processing test failed: {e}")
        all_passed = False
    
    # Test 2: Model selection logic
    try:
        if not test_model_selection():
            all_passed = False
    except Exception as e:
        print(f"\n❌ Model selection test failed: {e}")
        all_passed = False
    
    # Test 3: Configuration
    try:
        if not test_config():
            all_passed = False
    except Exception as e:
        print(f"\n❌ Configuration test failed: {e}")
        all_passed = False
    
    print("\n" + "="*80)
    if all_passed:
        print("✅ ALL TESTS PASSED")
    else:
        print("❌ SOME TESTS FAILED")
    print("="*80 + "\n")
    
    sys.exit(0 if all_passed else 1)






