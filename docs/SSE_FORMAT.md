# SSE Stream Format - Complete Specification

## Overview

The Audio Translation API returns SSE (Server-Sent Events) streams with:
1. **Metadata event** - Transcription, translation, processing times
2. **Audio chunks** - Base64-encoded PCM audio data
3. **Done event** - Completion summary

## SSE Stream Format

```
event: metadata
data: {"transcription": "僕は朝は卵豆腐とあとサラダ", "translation": "I'll have some egg tofu...", "source_language": "ja", "target_language": "en", "processing_time": {"asr_ms": 984.65, "translation_ms": 143.86}}

data: dHdlRXVhbmx2N3l4SHo2OWRvS0p2WWp2cWIxQnBLeTly...

data: T3FlRXVhbmx2N3l4SHo2OWRvS0p2WWp2cWIxQnBLeTly...

data: eW5sdjd5eEh6Njlkb0tKdllqdnFiMUJwS3k5cjM2enZm...

event: done
data: {"status": "complete", "total_audio_chunks": 23, "total_audio_bytes": 298700}
```

## Event Types

### 1. `event: metadata`

Sent at the beginning of the stream with translation metadata.

**Data format:**
```json
{
  "transcription": "Original transcribed text",
  "translation": "Translated text",
  "source_language": "ja",
  "target_language": "en",
  "processing_time": {
    "asr_ms": 984.65,
    "translation_ms": 143.86
  }
}
```

### 2. Audio Chunks (no event type)

Base64-encoded PCM audio chunks.

**Format:**
```
data: <base64_encoded_audio>

```

**Audio specs:**
- Encoding: PCM 32-bit float little-endian
- Sample rate: 24000 Hz
- Channels: 1 (mono)

### 3. `event: done`

Sent at the end of the stream.

**Data format:**
```json
{
  "status": "complete",
  "total_audio_chunks": 23,
  "total_audio_bytes": 298700
}
```

### 4. `event: error` (if error occurs)

Sent if an error occurs during streaming.

**Data format:**
```json
{
  "error": "Error message"
}
```

## Extracting Metadata from SSE

### Using bash/curl

```bash
# Save SSE stream
curl -N http://localhost:8000/api/v1/translate-audio ... > output.sse

# Extract metadata event
grep -A 1 "^event: metadata$" output.sse | grep "^data: " | sed 's/^data: //' | python3 -m json.tool
```

### Using the provided script

```bash
python extract_sse_metadata.py output.sse
```

**Output:**
```
============================================================
Metadata from SSE Stream
============================================================

Transcription: 僕は朝は卵豆腐とあとサラダ

Translation: I'll have some egg tofu in the morning and salad in the morning.

Source Language: ja
Target Language: en

Processing Times:
  ASR: 984.65ms
  Translation: 143.86ms
```

### Using Python

```python
import json

def extract_metadata(sse_file_path):
    with open(sse_file_path, 'r') as f:
        lines = f.readlines()
    
    for i, line in enumerate(lines):
        if line.strip() == "event: metadata":
            data_line = lines[i + 1].strip()
            if data_line.startswith("data: "):
                metadata = json.loads(data_line[6:])
                return metadata
    return None

metadata = extract_metadata('output.sse')
print(f"Transcription: {metadata['transcription']}")
print(f"Translation: {metadata['translation']}")
```

### Using JavaScript/Browser

```javascript
const eventSource = new EventSource('http://localhost:8000/api/v1/translate-audio?...');

// Listen for metadata event
eventSource.addEventListener('metadata', (event) => {
  const metadata = JSON.parse(event.data);
  console.log('Transcription:', metadata.transcription);
  console.log('Translation:', metadata.translation);
  console.log('Processing times:', metadata.processing_time);
});

// Listen for audio chunks
eventSource.onmessage = (event) => {
  const base64Audio = event.data;
  const audioBytes = Uint8Array.from(atob(base64Audio), c => c.charCodeAt(0));
  // Append to audio buffer
};

// Listen for done event
eventSource.addEventListener('done', (event) => {
  const summary = JSON.parse(event.data);
  console.log('Stream complete:', summary);
  eventSource.close();
});

// Listen for errors
eventSource.addEventListener('error', (event) => {
  const error = JSON.parse(event.data);
  console.error('Stream error:', error);
  eventSource.close();
});
```

## Test Script Enhancement

The `test_sse_streaming.sh` script now:
1. Captures the SSE response
2. Extracts metadata event
3. Displays transcription and translation
4. Shows processing times
5. Decodes audio chunks

**Run the test:**
```bash
./test_sse_streaming.sh
```

**Expected output:**
```
===================================
Extracting Metadata from SSE Stream
===================================

✅ Metadata found!

Transcription:
僕は朝は卵豆腐とあとサラダ

Translation:
I'll have some egg tofu in the morning and salad in the morning.

Languages:
  Source: ja
  Target: en

Processing Times:
  ASR: 984.65ms
  Translation: 143.86ms
```

## Benefits of SSE Metadata

1. **Self-contained**: All info in one stream (no need to parse headers)
2. **Browser-friendly**: EventSource API can access different event types
3. **Structured**: JSON format for easy parsing
4. **Real-time**: Metadata arrives before audio chunks
5. **Complete info**: Includes all pipeline details

## Comparison: Headers vs SSE Events

| Data | HTTP Headers | SSE Events |
|------|--------------|------------|
| Transcription | ✅ (base64) | ✅ (plain text) |
| Translation | ✅ (base64) | ✅ (plain text) |
| Languages | ✅ | ✅ |
| Processing times | ✅ (total only) | ✅ (per-step) |
| Access from browser | ❌ (limited) | ✅ (easy) |
| Access from curl | ✅ (with -i flag) | ✅ (in stream) |

**Recommendation**: Use SSE events for client-side processing, headers for quick metadata access.

## Audio Format Support

The API now supports more audio formats via pydub (which uses ffmpeg):
- ✅ WAV
- ✅ MP3
- ✅ M4A
- ✅ FLAC
- ✅ OGG
- ✅ WEBM
- ✅ And more...

**Note**: Requires ffmpeg to be installed for pydub to work with all formats.

