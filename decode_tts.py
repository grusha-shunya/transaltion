"""
Decode base64 PCM f32le TTS response to a playable WAV file.

Usage:
  1. Copy the full SSE response into a file called 'tts_response.txt'
     (just the base64 data lines, one per line, no 'data: ' prefix)
  2. Run: python3 decode_tts.py tts_response.txt output.wav

  Or paste the raw base64 into stdin:
     python3 decode_tts.py - output.wav
"""

import base64
import struct
import wave
import sys
import re


def decode_tts(input_path, output_path, sample_rate=24000):
    if input_path == "-":
        raw_text = sys.stdin.read()
    else:
        with open(input_path, "r") as f:
            raw_text = f.read()

    # Extract all base64 data chunks (lines starting with data: that contain base64)
    all_b64 = []
    for line in raw_text.splitlines():
        line = line.strip()
        # Skip SSE metadata lines
        if line.startswith("event:") or line.startswith('data: {') or line == "" or line.startswith("data: fxu"):
            if line.startswith("data: fxu"):
                # This is base64 data with 'data: ' prefix
                all_b64.append(line[6:])
            continue
        if line.startswith("data: "):
            b64 = line[6:].strip()
        else:
            b64 = line.strip()

        if not b64 or b64.startswith("{") or b64.startswith("event"):
            continue

        # Check if it looks like base64
        if re.match(r'^[A-Za-z0-9+/=]+$', b64[:20] if len(b64) > 20 else b64):
            all_b64.append(b64)

    if not all_b64:
        print("No base64 audio data found!")
        sys.exit(1)

    # Decode all chunks
    raw_pcm = b""
    for chunk in all_b64:
        try:
            raw_pcm += base64.b64decode(chunk)
        except Exception as e:
            print(f"Warning: skipping bad chunk ({e})")

    num_samples = len(raw_pcm) // 4
    duration = num_samples / sample_rate

    print(f"Decoded {len(all_b64)} chunks, {num_samples} samples, {duration:.2f}s")

    # Convert f32le to int16 WAV
    with wave.open(output_path, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        samples = struct.unpack(f"<{num_samples}f", raw_pcm)
        int16_data = b""
        for s in samples:
            s = max(-1.0, min(1.0, s))
            int16_data += struct.pack("<h", int(s * 32767))
        wf.writeframes(int16_data)

    print(f"Saved to {output_path}")


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: python3 decode_tts.py <input_file> <output.wav>")
        print("       python3 decode_tts.py - <output.wav>  (read from stdin)")
        sys.exit(1)

    decode_tts(sys.argv[1], sys.argv[2])
