#!/usr/bin/env python3
"""
Post-process Whisper transcriptions to remove hallucinations.
"""

import re
import librosa
import soundfile as sf
from typing import Tuple

def detect_hallucination(transcription: str, audio_duration: float, avg_chars_per_second: float = 5.0) -> Tuple[str, bool]:
    """
    Detect and remove hallucinated content from transcription.
    
    Args:
        transcription: The transcribed text
        audio_duration: Duration of audio in seconds
        avg_chars_per_second: Expected characters per second (Chinese: ~4-6)
    
    Returns:
        Tuple of (cleaned_text, was_hallucination_detected)
    """
    # Expected text length based on audio duration
    expected_max_length = int(audio_duration * avg_chars_per_second * 1.5)  # 50% margin
    
    hallucination_detected = False
    cleaned = transcription
    
    # 1. Remove duplicate punctuation (common hallucination pattern)
    if re.search(r'([？！。，；])\1+', cleaned):
        hallucination_detected = True
        cleaned = re.sub(r'([？！。，；])\1+', r'\1', cleaned)
        print(f"  ⚠️  Duplicate punctuation detected and removed")
    
    # 2. If text is much longer than expected, likely hallucination
    if len(cleaned) > expected_max_length:
        hallucination_detected = True
        print(f"  ⚠️  Text too long ({len(cleaned)} chars vs expected max {expected_max_length})")
        
        # Split by major sentence boundaries and keep only first part
        sentences = re.split(r'[？！。]', cleaned)
        if len(sentences) > 1:
            # Keep sentences until we reach expected length
            kept_sentences = []
            total_length = 0
            for sent in sentences:
                if total_length + len(sent) <= expected_max_length:
                    kept_sentences.append(sent)
                    total_length += len(sent)
                else:
                    break
            
            if kept_sentences:
                # Reconstruct with original punctuation
                cleaned = ''.join(kept_sentences)
                # Add back the punctuation from original
                match = re.search(r'[？！。]', transcription[len(cleaned):])
                if match:
                    cleaned += match.group()
                print(f"  ✓ Truncated to {len(cleaned)} chars")
    
    # 3. Remove trailing incomplete sentences
    if cleaned.endswith('。') or cleaned.endswith('？') or cleaned.endswith('！'):
        pass  # Sentence is complete
    else:
        # Remove incomplete trailing sentence
        last_punct = max(
            cleaned.rfind('。'),
            cleaned.rfind('？'),
            cleaned.rfind('！')
        )
        if last_punct > len(cleaned) * 0.6:  # Only if we have substantial content before
            cleaned = cleaned[:last_punct + 1]
            hallucination_detected = True
            print(f"  ⚠️  Removed incomplete trailing sentence")
    
    # 4. Detect repetitive patterns (common in hallucination)
    words = cleaned.split()
    if len(words) > 3:
        # Check for repeated 3-grams
        for i in range(len(words) - 5):
            trigram = ' '.join(words[i:i+3])
            if trigram in ' '.join(words[i+3:]):
                hallucination_detected = True
                print(f"  ⚠️  Repetitive pattern detected: '{trigram}'")
                break
    
    return cleaned, hallucination_detected


def postprocess_transcription(transcription: str, audio_path: str, language: str = 'chinese') -> dict:
    """
    Post-process transcription with hallucination detection.
    
    Args:
        transcription: Raw transcription
        audio_path: Path to audio file
        language: Language code
    
    Returns:
        Dictionary with cleaned text and metadata
    """
    # Load audio to get duration
    try:
        audio, sr = sf.read(audio_path)
        duration = len(audio) / sr
    except Exception as e:
        print(f"Warning: Could not load audio to get duration: {e}")
        duration = None
    
    # Set language-specific parameters
    if language in ['chinese', 'zh', 'zho']:
        avg_chars_per_sec = 5.0  # Chinese: ~4-6 characters per second
    elif language in ['japanese', 'ja', 'jpn']:
        avg_chars_per_sec = 6.0  # Japanese: ~5-7 characters per second
    elif language in ['korean', 'ko', 'kor']:
        avg_chars_per_sec = 5.5  # Korean: ~5-6 characters per second
    else:
        avg_chars_per_sec = 4.0  # Conservative default
    
    print(f"\n{'='*70}")
    print(f"POST-PROCESSING TRANSCRIPTION")
    print(f"{'='*70}")
    print(f"Audio duration: {duration:.2f}s" if duration else "Audio duration: unknown")
    print(f"Original text length: {len(transcription)} chars")
    print(f"Expected max length: {int(duration * avg_chars_per_sec * 1.5) if duration else 'N/A'} chars")
    print(f"\nOriginal transcription:")
    print(f"  {transcription}")
    
    if duration:
        cleaned, has_hallucination = detect_hallucination(transcription, duration, avg_chars_per_sec)
    else:
        cleaned = transcription
        has_hallucination = False
    
    print(f"\nCleaned transcription:")
    print(f"  {cleaned}")
    print(f"\nHallucination detected: {'Yes' if has_hallucination else 'No'}")
    print(f"Cleaned text length: {len(cleaned)} chars")
    print(f"{'='*70}\n")
    
    return {
        'original': transcription,
        'cleaned': cleaned,
        'has_hallucination': has_hallucination,
        'audio_duration': duration,
        'original_length': len(transcription),
        'cleaned_length': len(cleaned)
    }


if __name__ == "__main__":
    import sys
    
    # Test with the problematic transcription
    test_transcription = "请问，Rakuten Saikyo Plan 是不是包含2GB的海外免费流量？？是否可以使用更新的数据？。"
    test_audio = "/home/uwcuser/multilingual rakuten/rakuten ch 2.mp3"
    
    result = postprocess_transcription(test_transcription, test_audio, language='chinese')
    
    print("\n" + "="*70)
    print("RESULT:")
    print("="*70)
    print(f"Original: {result['original']}")
    print(f"Cleaned:  {result['cleaned']}")
    print(f"Removed:  {len(result['original']) - len(result['cleaned'])} chars")
    print("="*70)

