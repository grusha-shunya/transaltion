#!/usr/bin/env python3
"""
Test progressive SSE streaming from the Audio Translation API.
Demonstrates real-time event reception: transcription → translation → audio
"""

import sys
import httpx
import json
import base64
import asyncio
import time

async def test_progressive_sse(
    audio_file: str,
    source_lang: str = "ja",
    target_lang: str = "en",
    speaker_gender: str = "female"
):
    """Test progressive SSE streaming with timing."""
    
    print("=" * 70)
    print("Progressive SSE Streaming Test")
    print("=" * 70)
    print(f"\nConfiguration:")
    print(f"  Audio File: {audio_file}")
    print(f"  Source Language: {source_lang}")
    print(f"  Target Language: {target_lang}")
    print(f"  Speaker Gender: {speaker_gender}")
    print(f"\n" + "=" * 70)
    
    url = "http://localhost:8000/api/v1/translate-audio"
    
    try:
        files = {"audio": open(audio_file, "rb")}
    except FileNotFoundError:
        print(f"❌ Error: Audio file not found: {audio_file}")
        return
    
    data = {
        "source_lang": source_lang,
        "target_lang": target_lang,
        "speaker_gender": speaker_gender,
        "stream": True
    }
    
    # Track results
    transcription = None
    translation = None
    audio_chunks = []
    request_id = None
    
    # Track timing
    start_time = time.time()
    transcription_time = None
    translation_time = None
    first_audio_time = None
    complete_time = None
    
    async with httpx.AsyncClient(timeout=120.0) as client:
        try:
            async with client.stream("POST", url, files=files, data=data) as response:
                if response.status_code != 200:
                    print(f"❌ Error: HTTP {response.status_code}")
                    error_text = await response.aread()
                    print(f"   {error_text.decode()}")
                    return
                
                current_event = None
                
                async for line in response.aiter_lines():
                    line = line.strip()
                    
                    # Parse event type
                    if line.startswith("event: "):
                        current_event = line[7:]
                        continue
                    
                    # Parse data
                    if line.startswith("data: "):
                        data_content = line[6:]
                        
                        if current_event == "processing_start":
                            data_json = json.loads(data_content)
                            request_id = data_json.get('request_id')
                            elapsed = time.time() - start_time
                            print(f"\n[{elapsed:.2f}s] ✓ Processing Started")
                            print(f"           Request ID: {request_id}")
                        
                        elif current_event == "transcription":
                            data_json = json.loads(data_content)
                            transcription = data_json["transcription"]
                            transcription_time = time.time() - start_time
                            
                            print(f"\n[{transcription_time:.2f}s] ✓ Transcription Complete")
                            print(f"           Processing Time: {data_json['processing_time_ms']:.0f}ms")
                            print(f"           Detected Language: {data_json.get('detected_language', 'N/A')}")
                            print(f"           Text: {transcription}")
                        
                        elif current_event == "translation":
                            data_json = json.loads(data_content)
                            translation = data_json["translation"]
                            translation_time = time.time() - start_time
                            
                            print(f"\n[{translation_time:.2f}s] ✓ Translation Complete")
                            print(f"           Processing Time: {data_json['processing_time_ms']:.0f}ms")
                            print(f"           Speaker Gender: {data_json.get('speaker_gender', 'N/A')}")
                            print(f"           Text: {translation}")
                            print(f"\n[{translation_time:.2f}s] ⏳ Generating audio...")
                        
                        elif current_event == "done":
                            data_json = json.loads(data_content)
                            complete_time = time.time() - start_time
                            
                            print(f"\n[{complete_time:.2f}s] ✅ Processing Complete!")
                            print(f"           Total Audio Chunks: {data_json['total_audio_chunks']}")
                            print(f"           Total Audio Bytes: {data_json['total_audio_bytes']:,}")
                            print(f"\n           Pipeline Breakdown:")
                            print(f"             ASR: {data_json['processing_times']['asr_ms']:.0f}ms")
                            print(f"             Translation: {data_json['processing_times']['translation_ms']:.0f}ms")
                            print(f"             TTS: {(complete_time - translation_time) * 1000:.0f}ms (streaming)")
                            print(f"             Total: {complete_time * 1000:.0f}ms")
                            break
                        
                        elif current_event == "error":
                            data_json = json.loads(data_content)
                            elapsed = time.time() - start_time
                            print(f"\n[{elapsed:.2f}s] ❌ Error: {data_json['error']}")
                            print(f"           Type: {data_json.get('error_type', 'Unknown')}")
                            break
                        
                        else:
                            # Regular data event = audio chunk
                            if not data_content.startswith('{'):
                                if first_audio_time is None:
                                    first_audio_time = time.time() - start_time
                                    print(f"\n[{first_audio_time:.2f}s] 🎵 First Audio Chunk Received")
                                
                                audio_chunk = base64.b64decode(data_content)
                                audio_chunks.append(audio_chunk)
                                print(f"\r           Receiving audio: {len(audio_chunks)} chunks ({sum(len(c) for c in audio_chunks):,} bytes)", end="")
                        
                        current_event = None
        
        except Exception as e:
            print(f"\n❌ Exception: {e}")
            import traceback
            traceback.print_exc()
            return
    
    # Save audio
    print("\n")
    if audio_chunks:
        audio_bytes = b''.join(audio_chunks)
        output_file = "progressive_test_output.pcm"
        with open(output_file, "wb") as f:
            f.write(audio_bytes)
        print(f"\n✓ Audio saved to: {output_file}")
        print(f"  Size: {len(audio_bytes):,} bytes ({len(audio_bytes) / 1024:.2f} KB)")
        print(f"\n  To play:")
        print(f"    ffplay -f f32le -ar 24000 -ac 1 {output_file}")
        print(f"\n  To convert to WAV:")
        print(f"    ffmpeg -f f32le -ar 24000 -ac 1 -i {output_file} output.wav")
    
    # Summary
    print("\n" + "=" * 70)
    print("Summary")
    print("=" * 70)
    
    if transcription:
        print(f"\n✓ Transcription: {transcription}")
    
    if translation:
        print(f"✓ Translation: {translation}")
    
    if complete_time:
        print(f"\n✓ Timing:")
        print(f"  Time to transcription: {transcription_time:.2f}s")
        print(f"  Time to translation: {translation_time:.2f}s")
        print(f"  Time to first audio: {first_audio_time:.2f}s" if first_audio_time else "  No audio received")
        print(f"  Total time: {complete_time:.2f}s")
        
        # Calculate improvement
        print(f"\n✓ Progressive Advantage:")
        print(f"  User saw transcription {(complete_time - transcription_time):.2f}s before completion")
        print(f"  User saw translation {(complete_time - translation_time):.2f}s before completion")
        print(f"  That's {((complete_time - transcription_time) / complete_time * 100):.0f}% faster user feedback!")
    
    print("\n" + "=" * 70)


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Test progressive SSE streaming")
    parser.add_argument("audio_file", help="Path to audio file")
    parser.add_argument("--source-lang", "-s", default="ja", help="Source language (default: ja)")
    parser.add_argument("--target-lang", "-t", default="en", help="Target language (default: en)")
    parser.add_argument("--speaker-gender", "-g", default="female", choices=["male", "female"], 
                        help="Speaker gender (default: female)")
    
    args = parser.parse_args()
    
    asyncio.run(test_progressive_sse(
        args.audio_file,
        args.source_lang,
        args.target_lang,
        args.speaker_gender
    ))

