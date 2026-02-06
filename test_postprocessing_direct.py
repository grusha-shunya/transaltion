#!/usr/bin/env python3
"""
Direct test of post-processing function.
This tests the post-processing logic itself with mock translated outputs.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from poc_files.inference_nllb_multilingual import simple_postprocess, TERM_REPLACEMENTS

def test_postprocessing_function():
    """Test the post-processing function directly."""
    
    print("="*80)
    print("POST-PROCESSING FUNCTION TEST")
    print(f"Testing with {len(TERM_REPLACEMENTS)} term patterns")
    print("="*80)
    
    # Test cases: (input_text, expected_output, description)
    test_cases = [
        {
            "input": "Tell me about the 楽天最強プラン service.",
            "expected": "Tell me about the Rakuten Saikyo Plan service.",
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
            "input": "Visit our 渋谷 branch in 東京.",
            "expected": "Visit our Shibuya branch in Tokyo.",
            "description": "Multiple terms '渋谷' and '東京'"
        },
        {
            "input": "The Rakuten Fastest Plan is good.",
            "expected": "The Rakuten Saikyo Plan is good.",
            "description": "English variant 'Rakuten Fastest Plan' → 'Rakuten Saikyo Plan'"
        },
        {
            "input": "최강 플랜 is popular in 서울.",
            "expected": "Rakuten Saikyo Plan is popular in 서울.",
            "description": "Korean variant '최강 플랜' → 'Rakuten Saikyo Plan'"
        },
        {
            "input": "I'm using psycio plan for my phone.",
            "expected": "I'm using Rakuten Saikyo Plan for my phone.",
            "description": "Misspelling 'psycio plan' → 'Rakuten Saikyo Plan'"
        },
        {
            "input": "सबसे मजबूत प्लान is great.",
            "expected": "Rakuten Saikyo Plan is great.",
            "description": "Hindi variant 'सबसे मजबूत प्लान' → 'Rakuten Saikyo Plan'"
        },
        {
            "input": "No replacements needed here.",
            "expected": "No replacements needed here.",
            "description": "No terms to replace"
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

if __name__ == "__main__":
    success = test_postprocessing_function()
    sys.exit(0 if success else 1)






