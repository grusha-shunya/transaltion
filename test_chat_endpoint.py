#!/usr/bin/env python3
"""
Test script for the chat-audio endpoint.
Tests LLM-based conversational agent with audio input.
"""

import requests
import sys
import json
import base64
import wave
import io
from pathlib import Path

def test_chat_endpoint(audio_file_path: str, language: str = "en", api_url: str = "http://localhost:8000"):
    """
    Test the /api/v1/chat-audio endpoint with SSE streaming.
    
    Args:
        audio_file_path: Path to audio file
        language: Language code (e.g., 'en', 'ja', 'hi')
        api_url: API base URL
    """
    endpoint = f"{api_url}/api/v1/chat-audio"
    
    # Check if audio file exists
    audio_path = Path(audio_file_path)
    if not audio_path.exists():
        print(f"❌ Error: Audio file not found: {audio_file_path}")
        return False
    
    print(f"🎤 Testing Chat Endpoint")
    print(f"   Audio file: {audio_file_path}")
    print(f"   Language: {language}")
    print(f"   Endpoint: {endpoint}")
    print("-" * 60)
    
    # Prepare multipart form data
    with open(audio_file_path, 'rb') as audio_file:
        files = {
            'audio': (audio_path.name, audio_file, 'audio/wav')
        }
        data = {
            'source_lang': language,
            'speaker_gender': 'female',
            'stream': 'true',
            'session_id': 'test-session-123',
            'client_name': 'Test Client',
            'agent_name': 'AI Assistant'
        }
        
        print("📤 Sending request...")
        
        try:
            # Make streaming request
            response = requests.post(
                endpoint,
                files=files,
                data=data,
                stream=True,
                timeout=120
            )
            
            if response.status_code != 200:
                print(f"❌ Error: HTTP {response.status_code}")
                print(f"   Response: {response.text}")
                return False
            
            print("✅ Connection established, receiving SSE stream...\n")
            
            # Parse SSE stream
            audio_chunks = []
            transcription = None
            llm_response = None
            total_chunks = 0
            
            for line in response.iter_lines(decode_unicode=True):
                if not line:
                    continue
                
                if line.startswith('event:'):
                    event_type = line.split(':', 1)[1].strip()
                    print(f"📨 Event: {event_type}")
                    
                elif line.startswith('data:'):
                    data_content = line.split(':', 1)[1].strip()
                    
                    # Try to parse as JSON (for events)
                    try:
                        event_data = json.loads(data_content)
                        
                        if 'transcription' in event_data:
                            transcription = event_data['transcription']
                            print(f"   🗣️  Client said: {transcription}")
                            print(f"   ⏱️  ASR time: {event_data.get('processing_time_ms', 0):.0f}ms")
                            
                        elif 'llm_response' in event_data:
                            llm_response = event_data['llm_response']
                            print(f"   🤖 Agent responds: {llm_response}")
                            print(f"   ⏱️  LLM time: {event_data.get('processing_time_ms', 0):.0f}ms")
                            
                        elif 'status' in event_data:
                            if event_data['status'] == 'complete':
                                total_chunks = event_data.get('total_audio_chunks', 0)
                                total_bytes = event_data.get('total_audio_bytes', 0)
                                print(f"   ✅ Complete: {total_chunks} chunks, {total_bytes} bytes")
                                
                                # Show timing breakdown
                                if 'processing_times' in event_data:
                                    times = event_data['processing_times']
                                    print(f"   ⏱️  Total processing breakdown:")
                                    print(f"      - ASR: {times.get('asr_ms', 0):.0f}ms")
                                    print(f"      - LLM: {times.get('llm_ms', 0):.0f}ms")
                                    
                            elif event_data['status'] == 'error':
                                print(f"   ❌ Error: {event_data.get('error', 'Unknown error')}")
                                
                    except json.JSONDecodeError:
                        # It's a base64 audio chunk
                        try:
                            audio_chunk = base64.b64decode(data_content)
                            audio_chunks.append(audio_chunk)
                            if len(audio_chunks) % 5 == 0:  # Print progress every 5 chunks
                                print(f"   🔊 Received {len(audio_chunks)} audio chunks...")
                        except Exception as e:
                            print(f"   ⚠️  Could not decode audio chunk: {e}")
            
            print("\n" + "=" * 60)
            print("📊 Summary:")
            print(f"   Client: \"{transcription}\"")
            print(f"   Agent: \"{llm_response}\"")
            print(f"   Audio chunks received: {len(audio_chunks)}")
            
            # Optionally save the audio
            if audio_chunks:
                import wave
                import numpy as np

                output_wav = "chat_response_output3.wav"
                # The server streams f32le (float32, little endian), 24000 Hz, mono
                audio_bytes = b''.join(audio_chunks)
                audio_array = np.frombuffer(audio_bytes, dtype=np.float32)

                # Normalize to int16 for WAV output (optional, but safer for playback)
                audio_int16 = np.int16(np.clip(audio_array * 32767, -32768, 32767))

                with wave.open(output_wav, 'wb') as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)  # 2 bytes for int16
                    wf.setframerate(24000)
                    wf.writeframes(audio_int16.tobytes())

                print(f"   💾 Saved audio to: {output_wav}")
                print(f"   ℹ️  Play with: ffplay -autoexit {output_wav} or any standard audio player")
            print("\n✅ Test completed successfully!")
            return True
            
        except requests.exceptions.RequestException as e:
            print(f"❌ Request failed: {e}")
            return False
        except Exception as e:
            print(f"❌ Unexpected error: {e}")
            import traceback
            traceback.print_exc()
            return False


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python test_chat_endpoint.py <audio_file> [language] [api_url]")
        print("Example: python test_chat_endpoint.py audio.wav en http://localhost:8000")
        sys.exit(1)
    
    audio_file = sys.argv[1]
    language = sys.argv[2] if len(sys.argv) > 2 else "en"
    api_url = sys.argv[3] if len(sys.argv) > 3 else "http://localhost:8000"
    
    success = test_chat_endpoint(audio_file, language, api_url)
    sys.exit(0 if success else 1)
