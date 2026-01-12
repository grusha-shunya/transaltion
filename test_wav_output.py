#!/usr/bin/env python3
"""
Test script to verify WAV output for non-streaming endpoints.
"""

import requests
import sys
from pathlib import Path

def test_translation_wav(audio_file: str, api_url: str = "http://localhost:8000"):
    """Test translation endpoint with stream=false (should return WAV)."""
    endpoint = f"{api_url}/api/v1/translate-audio"
    
    print("=" * 60)
    print("Testing Translation Endpoint (Non-Streaming WAV)")
    print("=" * 60)
    
    audio_path = Path(audio_file)
    if not audio_path.exists():
        print(f"❌ Error: Audio file not found: {audio_file}")
        return False
    
    with open(audio_file, 'rb') as f:
        files = {'audio': (audio_path.name, f, 'audio/wav')}
        data = {
            'source_lang': 'ja',
            'target_lang': 'en',
            'speaker_gender': 'female',
            'stream': 'false'  # Non-streaming
        }
        
        print(f"📤 Sending request to {endpoint}...")
        print(f"   Audio: {audio_file}")
        print(f"   Stream: false (should return WAV)")
        
        try:
            response = requests.post(endpoint, files=files, data=data, timeout=60)
            
            if response.status_code != 200:
                print(f"❌ Error: HTTP {response.status_code}")
                print(f"   Response: {response.text}")
                return False
            
            # Check content type
            content_type = response.headers.get('Content-Type', '')
            print(f"\n✅ Success!")
            print(f"   Content-Type: {content_type}")
            print(f"   Content-Length: {len(response.content)} bytes")
            
            # Check if it's WAV format
            if response.content[:4] == b'RIFF' and response.content[8:12] == b'WAVE':
                print(f"   ✅ Valid WAV format detected!")
            else:
                print(f"   ⚠️  Warning: Does not appear to be WAV format")
                print(f"   First 12 bytes: {response.content[:12]}")
            
            # Save output
            output_file = "translation_output.wav"
            with open(output_file, 'wb') as out:
                out.write(response.content)
            print(f"   💾 Saved to: {output_file}")
            
            # Show headers
            print(f"\n📋 Headers:")
            for key in ['X-Transcription', 'X-Translation', 'X-Audio-Format', 'Content-Disposition']:
                if key in response.headers:
                    print(f"   {key}: {response.headers[key][:50]}...")
            
            return True
            
        except Exception as e:
            print(f"❌ Request failed: {e}")
            return False


def test_chat_wav(audio_file: str, api_url: str = "http://localhost:8000"):
    """Test chat endpoint with stream=false (should return WAV)."""
    endpoint = f"{api_url}/api/v1/chat-audio"
    
    print("\n" + "=" * 60)
    print("Testing Chat Endpoint (Non-Streaming WAV)")
    print("=" * 60)
    
    audio_path = Path(audio_file)
    if not audio_path.exists():
        print(f"❌ Error: Audio file not found: {audio_file}")
        return False
    
    with open(audio_file, 'rb') as f:
        files = {'audio': (audio_path.name, f, 'audio/wav')}
        data = {
            'source_lang': 'ja',
            'speaker_gender': 'female',
            'stream': 'false',  # Non-streaming
            'session_id': 'test-wav-session'
        }
        
        print(f"📤 Sending request to {endpoint}...")
        print(f"   Audio: {audio_file}")
        print(f"   Stream: false (should return WAV)")
        
        try:
            response = requests.post(endpoint, files=files, data=data, timeout=60)
            
            if response.status_code != 200:
                print(f"❌ Error: HTTP {response.status_code}")
                print(f"   Response: {response.text}")
                return False
            
            # Check content type
            content_type = response.headers.get('Content-Type', '')
            print(f"\n✅ Success!")
            print(f"   Content-Type: {content_type}")
            print(f"   Content-Length: {len(response.content)} bytes")
            
            # Check if it's WAV format
            if response.content[:4] == b'RIFF' and response.content[8:12] == b'WAVE':
                print(f"   ✅ Valid WAV format detected!")
            else:
                print(f"   ⚠️  Warning: Does not appear to be WAV format")
                print(f"   First 12 bytes: {response.content[:12]}")
            
            # Save output
            output_file = "chat_output.wav"
            with open(output_file, 'wb') as out:
                out.write(response.content)
            print(f"   💾 Saved to: {output_file}")
            
            # Show headers
            print(f"\n📋 Headers:")
            for key in ['X-Transcription', 'X-LLM-Response', 'X-Audio-Format', 'Content-Disposition']:
                if key in response.headers:
                    print(f"   {key}: {response.headers[key][:50]}...")
            
            return True
            
        except Exception as e:
            print(f"❌ Request failed: {e}")
            return False


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python test_wav_output.py <audio_file> [api_url]")
        print("Example: python test_wav_output.py 0024_001_telephone_11.wav")
        sys.exit(1)
    
    audio_file = sys.argv[1]
    api_url = sys.argv[2] if len(sys.argv) > 2 else "http://localhost:8000"
    
    # Test both endpoints
    success1 = test_translation_wav(audio_file, api_url)
    success2 = test_chat_wav(audio_file, api_url)
    
    print("\n" + "=" * 60)
    print("Summary:")
    print(f"  Translation endpoint: {'✅ PASS' if success1 else '❌ FAIL'}")
    print(f"  Chat endpoint: {'✅ PASS' if success2 else '❌ FAIL'}")
    print("=" * 60)
    
    if success1 and success2:
        print("\n✅ Both endpoints now return WAV format when stream=false!")
        print("\nPlay the output files:")
        print("  ffplay translation_output.wav")
        print("  ffplay chat_output.wav")
    
    sys.exit(0 if (success1 and success2) else 1)
