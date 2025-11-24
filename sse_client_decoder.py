#!/usr/bin/env python3
"""
Client example for consuming the SSE audio stream from the API.
Receives base64-encoded audio chunks via SSE and reconstructs the audio file.
"""

import sys
import base64
import argparse
from pathlib import Path


def decode_sse_audio_file(sse_file_path: str, output_audio_path: str):
    """
    Decode SSE audio file (base64 chunks) to raw PCM audio.
    
    Args:
        sse_file_path: Path to SSE file downloaded from the API
        output_audio_path: Path to save decoded audio
    """
    print(f"Reading SSE file: {sse_file_path}")
    
    with open(sse_file_path, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    audio_chunks = []
    chunk_count = 0
    
    for line in lines:
        line = line.strip()
        
        # Look for data lines
        if line.startswith("data: "):
            data_content = line[6:]  # Remove "data: " prefix
            
            # Skip event metadata (JSON)
            if data_content.startswith("{"):
                continue
            
            # Decode base64 audio chunk
            try:
                audio_chunk = base64.b64decode(data_content)
                audio_chunks.append(audio_chunk)
                chunk_count += 1
                print(f"\rDecoded chunk {chunk_count}: {len(audio_chunk)} bytes", end="")
            except Exception as e:
                print(f"\nWarning: Failed to decode chunk: {e}")
                continue
    
    print()  # New line after progress
    
    # Combine all chunks
    if audio_chunks:
        audio_bytes = b''.join(audio_chunks)
        
        # Save to file
        with open(output_audio_path, 'wb') as f:
            f.write(audio_bytes)
        
        print(f"\n✅ Success!")
        print(f"Total chunks: {chunk_count}")
        print(f"Total audio bytes: {len(audio_bytes):,} ({len(audio_bytes) / 1024:.2f} KB)")
        print(f"Audio saved to: {output_audio_path}")
        print(f"\nTo play the audio (requires ffmpeg):")
        print(f"  ffplay -f f32le -ar 24000 -ac 1 {output_audio_path}")
        print(f"\nTo convert to WAV:")
        print(f"  ffmpeg -f f32le -ar 24000 -ac 1 -i {output_audio_path} output.wav")
    else:
        print("❌ No audio chunks found in SSE file")


def stream_and_decode_curl_output():
    """
    Read SSE stream from stdin (piped from curl) and decode to audio.
    
    Usage:
        curl -N http://localhost:8000/api/v1/translate-audio ... | python sse_client_decoder.py --stdin output.pcm
    """
    print("Reading SSE stream from stdin...")
    print("Press Ctrl+C to stop\n")
    
    audio_chunks = []
    chunk_count = 0
    
    try:
        for line in sys.stdin:
            line = line.strip()
            
            # Look for data lines
            if line.startswith("data: "):
                data_content = line[6:]  # Remove "data: " prefix
                
                # Skip event metadata (JSON)
                if data_content.startswith("{"):
                    continue
                
                # Decode base64 audio chunk
                try:
                    audio_chunk = base64.b64decode(data_content)
                    audio_chunks.append(audio_chunk)
                    chunk_count += 1
                    print(f"\rReceived chunk {chunk_count}: {len(audio_chunk)} bytes", end="")
                except Exception as e:
                    continue
    
    except KeyboardInterrupt:
        print("\n\nStream interrupted by user")
    
    print()  # New line
    
    # Combine and save
    if audio_chunks:
        audio_bytes = b''.join(audio_chunks)
        return audio_bytes, chunk_count
    
    return None, 0


def main():
    parser = argparse.ArgumentParser(
        description="Decode SSE audio stream from the Audio Translation API"
    )
    parser.add_argument(
        "--file",
        "-f",
        help="Path to SSE file to decode"
    )
    parser.add_argument(
        "--output",
        "-o",
        default="output.pcm",
        help="Output audio file path (default: output.pcm)"
    )
    parser.add_argument(
        "--stdin",
        action="store_true",
        help="Read from stdin (pipe from curl)"
    )
    
    args = parser.parse_args()
    
    if args.stdin:
        # Read from stdin (piped from curl)
        audio_bytes, chunk_count = stream_and_decode_curl_output()
        
        if audio_bytes:
            output_path = args.output
            with open(output_path, 'wb') as f:
                f.write(audio_bytes)
            
            print(f"\n✅ Success!")
            print(f"Total chunks: {chunk_count}")
            print(f"Total audio bytes: {len(audio_bytes):,} ({len(audio_bytes) / 1024:.2f} KB)")
            print(f"Audio saved to: {output_path}")
            print(f"\nTo play the audio (requires ffmpeg):")
            print(f"  ffplay -f f32le -ar 24000 -ac 1 {output_path}")
        else:
            print("❌ No audio received")
            sys.exit(1)
    
    elif args.file:
        # Decode existing SSE file
        decode_sse_audio_file(args.file, args.output)
    
    else:
        parser.print_help()
        print("\nExamples:")
        print("  # Decode existing SSE file")
        print("  python sse_client_decoder.py --file output.sse --output audio.pcm")
        print("\n  # Stream from API and decode")
        print("  curl -N http://localhost:8000/api/v1/translate-audio -F 'audio=@input.wav' \\")
        print("    -F 'source_lang=ja' -F 'target_lang=en' | python sse_client_decoder.py --stdin --output audio.pcm")


if __name__ == "__main__":
    main()

