# Testing Guide

**Comprehensive testing guide for the Audio Translation API**

This guide covers all aspects of testing the Audio Translation API, including unit tests, integration tests, end-to-end tests, and performance testing.

---

## Table of Contents

- [Overview](#overview)
- [Testing Prerequisites](#testing-prerequisites)
- [Quick Test](#quick-test)
- [Integration Testing](#integration-testing)
- [API Endpoint Testing](#api-endpoint-testing)
- [Service Testing](#service-testing)
- [Performance Testing](#performance-testing)
- [Load Testing](#load-testing)
- [Test Utilities](#test-utilities)
- [Automated Testing](#automated-testing)
- [CI/CD Integration](#cicd-integration)
- [Troubleshooting Tests](#troubleshooting-tests)

---

## Overview

The testing strategy for the Audio Translation API includes:

1. **Health Check Testing** - Verify API and services are ready
2. **Integration Testing** - End-to-end audio translation pipeline
3. **Service Testing** - Individual service validation (ASR, Translation, TTS)
4. **API Testing** - Request/response validation
5. **Performance Testing** - Latency and throughput measurement
6. **Load Testing** - Concurrent request handling

---

## Testing Prerequisites

### Required Tools

```bash
# cURL (for HTTP requests)
sudo apt install curl

# jq (for JSON parsing)
sudo apt install jq

# ffmpeg (for audio format conversion)
sudo apt install ffmpeg

# Python 3 with required libraries
pip install httpx pytest pytest-asyncio
```

### Test Audio Files

Prepare test audio files in various formats:

```bash
# Place test audio in project root
translation-poc/
├── 0024_001_telephone_11.wav  # Sample Japanese audio (provided)
├── test_audio_en.wav          # English audio
├── test_audio_hi.mp3          # Hindi audio
└── test_audio_long.wav        # Long audio (>2 minutes)
```

### Environment Setup

```bash
# Ensure API is running
python main.py

# Or with uvicorn
uvicorn api.main:app --host 0.0.0.0 --port 8000

# Verify server is up
curl http://localhost:8000/health
```

---

## Quick Test

### 1. Health Check Test

Verify the API and all services are operational:

```bash
curl -s http://localhost:8000/health | jq
```

**Expected Output:**
```json
{
  "status": "healthy",
  "services": {
    "asr": "ready",
    "translation": "ready",
    "tts": "ready"
  },
  "models_loaded": true,
  "gpu_available": true
}
```

**Validation:**
- ✅ Status should be `"healthy"`
- ✅ All services should be `"ready"`
- ✅ `models_loaded` should be `true`

### 2. Basic Translation Test

Test audio translation with default settings:

```bash
curl -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@0024_001_telephone_11.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "stream=false" \
  --output test_output.pcm
```

**Validation:**
- ✅ HTTP status 200
- ✅ Output file created
- ✅ File size > 0 bytes
- ✅ Audio is playable

**Play the output:**
```bash
ffplay -f f32le -ar 24000 -ac 1 test_output.pcm
```

---

## Integration Testing

### Automated Integration Test Script

The project includes a comprehensive test script:

```bash
./test_sse_streaming.sh
```

This script tests:
1. ✅ Health check endpoint
2. ✅ Audio translation with SSE streaming
3. ✅ SSE format validation
4. ✅ Metadata extraction
5. ✅ Audio decoding
6. ✅ WAV conversion

### Manual Integration Test

**Step 1: Translate Audio**
```bash
curl -N -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@0024_001_telephone_11.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "speaker_gender=female" \
  -F "stream=true" \
  --output test_output.sse
```

**Step 2: Validate SSE Format**
```bash
# Check for SSE structure
head -20 test_output.sse

# Count data lines
grep -c "^data: " test_output.sse
```

**Expected:**
- `event: metadata` line at start
- Multiple `data: <base64>` lines
- `event: done` line at end

**Step 3: Extract Metadata**
```bash
# Extract metadata event
grep -A 1 "^event: metadata$" test_output.sse | grep "^data: " | sed 's/^data: //' | jq
```

**Expected Output:**
```json
{
  "transcription": "もしもし、こちらは田中です。",
  "translation": "Hello, this is Tanaka.",
  "source_language": "ja",
  "target_language": "en",
  "speaker_gender": "female",
  "processing_time": {
    "asr_ms": 1234.56,
    "translation_ms": 567.89
  }
}
```

**Step 4: Decode Audio**
```bash
python sse_client_decoder.py --file test_output.sse --output test_output.pcm
```

**Step 5: Convert to WAV**
```bash
ffmpeg -f f32le -ar 24000 -ac 1 -i test_output.pcm test_output.wav
```

**Step 6: Verify Audio**
```bash
# Play audio
ffplay test_output.wav

# Check audio properties
ffprobe test_output.wav
```

---

## API Endpoint Testing

### Test Health Endpoint

**Test 1: Basic Health Check**
```bash
curl -i http://localhost:8000/health
```

**Expected:**
- Status: `200 OK`
- Content-Type: `application/json`
- Body contains service status

**Test 2: Health Check During Startup**
```bash
# Restart server and immediately check health
python main.py &
sleep 2
curl -s http://localhost:8000/health | jq .models_loaded
# Should be true if models loaded
```

### Test Translation Endpoint

#### Test 1: Valid Request (Streaming)

```bash
curl -i -N -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@0024_001_telephone_11.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "speaker_gender=female" \
  -F "stream=true" \
  --output test1_output.sse
```

**Expected:**
- Status: `200 OK`
- Content-Type: `text/event-stream`
- Headers: `X-Transcription`, `X-Translation`, `X-Processing-Time`
- Body: Valid SSE format

**Validation:**
```bash
# Check headers
grep "X-Transcription" test1_output.sse

# Validate SSE format
head -10 test1_output.sse
```

#### Test 2: Valid Request (Non-Streaming)

```bash
curl -i -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@0024_001_telephone_11.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "speaker_gender=male" \
  -F "stream=false" \
  --output test2_output.pcm
```

**Expected:**
- Status: `200 OK`
- Content-Type: `audio/pcm`
- Headers: Same as streaming mode
- Body: Raw PCM audio

**Validation:**
```bash
# Check file size
ls -lh test2_output.pcm

# Play audio
ffplay -f f32le -ar 24000 -ac 1 test2_output.pcm
```

#### Test 3: Invalid Language Code

```bash
curl -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@0024_001_telephone_11.wav" \
  -F "source_lang=xyz" \
  -F "target_lang=en" \
  -F "stream=false"
```

**Expected:**
- Status: `400 Bad Request`
- Body: `{"detail": "Unsupported ISO language code: xyz"}`

#### Test 4: Invalid Speaker Gender

```bash
curl -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@0024_001_telephone_11.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "speaker_gender=other"
```

**Expected:**
- Status: `400 Bad Request`
- Body: `{"detail": "Invalid speaker_gender 'other'. Must be 'male' or 'female'."}`

#### Test 5: Missing Required Parameters

```bash
curl -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@0024_001_telephone_11.wav" \
  -F "source_lang=ja"
```

**Expected:**
- Status: `422 Unprocessable Entity`
- Body: Validation error for missing `target_lang`

#### Test 6: Invalid Audio Format

```bash
# Create a text file disguised as audio
echo "This is not audio" > fake_audio.wav

curl -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@fake_audio.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en"
```

**Expected:**
- Status: `400 Bad Request`
- Body: `{"detail": "Invalid audio file: ..."}`

#### Test 7: Audio Too Long

```bash
# Create a long audio file (>5 minutes)
ffmpeg -f lavfi -i anullsrc=r=16000:cl=mono -t 360 -acodec pcm_s16le long_audio.wav

curl -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@long_audio.wav" \
  -F "source_lang=en" \
  -F "target_lang=es"
```

**Expected:**
- Status: `400 Bad Request`
- Body: `{"detail": "Audio duration (360.00s) exceeds maximum (300s)"}`

#### Test 8: Different Audio Formats

```bash
# Test WAV
curl -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@test.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  --output test_wav.pcm

# Test MP3
curl -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@test.mp3" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  --output test_mp3.pcm

# Test M4A
curl -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@test.m4a" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  --output test_m4a.pcm

# Test WebM
curl -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@test.webm" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  --output test_webm.pcm
```

**Expected:** All formats should work (HTTP 200)

#### Test 9: Multiple Language Pairs

```bash
# Japanese to English
curl -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@ja_audio.wav" -F "source_lang=ja" -F "target_lang=en" \
  --output ja_to_en.pcm

# Hindi to English
curl -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@hi_audio.wav" -F "source_lang=hi" -F "target_lang=en" \
  --output hi_to_en.pcm

# Spanish to French
curl -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@es_audio.wav" -F "source_lang=es" -F "target_lang=fr" \
  --output es_to_fr.pcm
```

#### Test 10: Gender-Specific Voices

```bash
# Female voice
curl -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@test.wav" -F "source_lang=ja" -F "target_lang=en" \
  -F "speaker_gender=female" --output female_voice.pcm

# Male voice
curl -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@test.wav" -F "source_lang=ja" -F "target_lang=en" \
  -F "speaker_gender=male" --output male_voice.pcm

# Compare audio outputs
ffplay female_voice.pcm  # Listen to female voice
ffplay male_voice.pcm    # Listen to male voice
```

---

## Service Testing

### Test ASR Service

**Test 1: Direct ASR Service Test**

```python
from services.asr_service import ASRService
import numpy as np
import soundfile as sf

# Initialize service
asr = ASRService(
    model_path="/path/to/whisper-model",
    device="cuda",
    compute_type="float16"
)

# Load test audio
audio, sr = sf.read("test_audio.wav")

# Transcribe
result = asr.transcribe(audio, language="ja", beam_size=5)

print("Transcription:", result['text'])
print("Language:", result['language'])
print("Confidence:", result['language_probability'])
print("Segments:", len(result['segments']))
```

**Test 2: Language Detection**

```python
# Test language detection
detected_lang = asr.detect_language(audio)
print(f"Detected language: {detected_lang}")
```

**Test 3: Language Support Check**

```python
# Check supported languages
test_languages = ['en', 'ja', 'hi', 'xyz']
for lang in test_languages:
    supported = asr.is_language_supported(lang)
    print(f"{lang}: {'✅ Supported' if supported else '❌ Not supported'}")
```

### Test Translation Service

**Test 1: Direct Translation Service Test**

```python
from services.translation_service import TranslationService

# Initialize service
translator = TranslationService(
    model_path="/path/to/nllb-model",
    tokenizer_name="facebook/nllb-200-distilled-600M",
    device="cuda"
)

# Test translation
text = "こんにちは、世界"
translated, latency = translator.translate(
    text,
    src_lang="jpn_Jpan",
    tgt_lang="eng_Latn"
)

print(f"Original: {text}")
print(f"Translated: {translated}")
print(f"Latency: {latency * 1000:.2f}ms")
```

**Test 2: Batch Translation**

```python
# Test batch translation
texts = [
    "こんにちは",
    "ありがとう",
    "さようなら"
]

results = translator.translate_batch(
    texts,
    src_lang="jpn_Jpan",
    tgt_lang="eng_Latn"
)

for original, (translated, latency) in zip(texts, results):
    print(f"{original} → {translated} ({latency*1000:.2f}ms)")
```

### Test TTS Service

**Test 1: Direct TTS Service Test**

```python
from services.tts_service import TTSService
import asyncio

async def test_tts():
    # Initialize service
    tts = TTSService(
        api_key="your_api_key",
        api_version="2025-04-16"
    )
    
    # Test synthesis
    text = "Hello, this is a test of the text to speech system."
    audio_chunks = []
    
    async for chunk in tts.synthesize_stream(text, "en", gender="female"):
        audio_chunks.append(chunk)
    
    # Save audio
    audio_bytes = b''.join(audio_chunks)
    with open("tts_test_output.pcm", "wb") as f:
        f.write(audio_bytes)
    
    print(f"Generated {len(audio_chunks)} chunks")
    print(f"Total size: {len(audio_bytes)} bytes")

asyncio.run(test_tts())
```

**Test 2: Voice Configuration Test**

```python
# Test voice configuration for different languages
languages = ['en', 'ja', 'hi', 'fr', 'de']
genders = ['male', 'female']

for lang in languages:
    for gender in genders:
        voice_config = tts.get_voice_config(lang, gender)
        print(f"{lang} ({gender}): {voice_config['description']}")
```

### Test Audio Processor

**Test 1: Audio Validation**

```python
from services.audio_processor import AudioProcessor

processor = AudioProcessor()

# Test valid audio
with open("test_audio.wav", "rb") as f:
    audio_bytes = f.read()

try:
    is_valid = processor.validate_audio(audio_bytes, max_duration=300)
    print("✅ Audio is valid")
except ValueError as e:
    print(f"❌ Audio validation failed: {e}")
```

**Test 2: Format Conversion**

```python
# Test audio conversion
audio_array = processor.file_to_numpy(audio_bytes, target_sr=16000)

print(f"Audio shape: {audio_array.shape}")
print(f"Audio dtype: {audio_array.dtype}")
print(f"Duration: {len(audio_array) / 16000:.2f}s")
print(f"Min value: {audio_array.min()}")
print(f"Max value: {audio_array.max()}")
```

---

## Performance Testing

### Latency Testing

**Test Script: `test_latency.sh`**

```bash
#!/bin/bash

echo "==================================="
echo "Audio Translation API - Latency Test"
echo "==================================="

AUDIO_FILE="test_audio.wav"
ITERATIONS=10

echo "Running $ITERATIONS iterations..."
echo ""

total_time=0

for i in $(seq 1 $ITERATIONS); do
    echo "Iteration $i/$ITERATIONS"
    
    start_time=$(date +%s.%N)
    
    curl -s -X POST "http://localhost:8000/api/v1/translate-audio" \
      -F "audio=@$AUDIO_FILE" \
      -F "source_lang=ja" \
      -F "target_lang=en" \
      -F "stream=false" \
      --output /dev/null
    
    end_time=$(date +%s.%N)
    elapsed=$(echo "$end_time - $start_time" | bc)
    total_time=$(echo "$total_time + $elapsed" | bc)
    
    echo "  Time: ${elapsed}s"
    echo ""
done

avg_time=$(echo "scale=2; $total_time / $ITERATIONS" | bc)

echo "==================================="
echo "Results:"
echo "  Total time: ${total_time}s"
echo "  Average time: ${avg_time}s"
echo "==================================="
```

**Run test:**
```bash
chmod +x test_latency.sh
./test_latency.sh
```

### Component Timing

**Test individual components:**

```python
import time
import httpx

async def test_component_timing():
    url = "http://localhost:8000/api/v1/translate-audio"
    
    files = {"audio": open("test_audio.wav", "rb")}
    data = {
        "source_lang": "ja",
        "target_lang": "en",
        "stream": False
    }
    
    start = time.time()
    
    async with httpx.AsyncClient() as client:
        response = await client.post(url, files=files, data=data, timeout=300.0)
        
    total_time = time.time() - start
    
    # Get processing time from header
    processing_time = float(response.headers.get("X-Processing-Time", 0))
    
    print(f"Total request time: {total_time*1000:.2f}ms")
    print(f"Server processing time: {processing_time:.2f}ms")
    print(f"Network overhead: {(total_time*1000 - processing_time):.2f}ms")
```

### Throughput Testing

**Test Script: `test_throughput.py`**

```python
import asyncio
import httpx
import time
from pathlib import Path

async def translate_audio(client, audio_file, request_id):
    """Single translation request"""
    url = "http://localhost:8000/api/v1/translate-audio"
    
    files = {"audio": open(audio_file, "rb")}
    data = {
        "source_lang": "ja",
        "target_lang": "en",
        "stream": False
    }
    
    start = time.time()
    try:
        response = await client.post(url, files=files, data=data, timeout=300.0)
        elapsed = time.time() - start
        
        return {
            "request_id": request_id,
            "status": "success",
            "time": elapsed,
            "status_code": response.status_code
        }
    except Exception as e:
        elapsed = time.time() - start
        return {
            "request_id": request_id,
            "status": "failed",
            "time": elapsed,
            "error": str(e)
        }

async def test_concurrent_requests(audio_file, num_requests):
    """Test concurrent request handling"""
    async with httpx.AsyncClient() as client:
        tasks = [
            translate_audio(client, audio_file, i)
            for i in range(num_requests)
        ]
        
        start = time.time()
        results = await asyncio.gather(*tasks)
        total_time = time.time() - start
        
        # Calculate statistics
        success_count = sum(1 for r in results if r["status"] == "success")
        failed_count = sum(1 for r in results if r["status"] == "failed")
        
        times = [r["time"] for r in results if r["status"] == "success"]
        avg_time = sum(times) / len(times) if times else 0
        min_time = min(times) if times else 0
        max_time = max(times) if times else 0
        
        print(f"\n=================================")
        print(f"Throughput Test Results")
        print(f"=================================")
        print(f"Total requests: {num_requests}")
        print(f"Successful: {success_count}")
        print(f"Failed: {failed_count}")
        print(f"Total time: {total_time:.2f}s")
        print(f"Throughput: {num_requests/total_time:.2f} requests/sec")
        print(f"\nLatency Statistics:")
        print(f"  Average: {avg_time:.2f}s")
        print(f"  Min: {min_time:.2f}s")
        print(f"  Max: {max_time:.2f}s")
        print(f"=================================\n")

# Run tests
if __name__ == "__main__":
    audio_file = "test_audio.wav"
    
    print("Testing with 5 concurrent requests...")
    asyncio.run(test_concurrent_requests(audio_file, 5))
    
    print("\nTesting with 10 concurrent requests...")
    asyncio.run(test_concurrent_requests(audio_file, 10))
```

**Run test:**
```bash
python test_throughput.py
```

---

## Load Testing

### Using Apache Bench (ab)

**Install:**
```bash
sudo apt install apache2-utils
```

**Test (simple GET):**
```bash
ab -n 100 -c 10 http://localhost:8000/health
```

**Explanation:**
- `-n 100`: 100 requests total
- `-c 10`: 10 concurrent requests

### Using vegeta

**Install:**
```bash
go install github.com/tsenart/vegeta@latest
```

**Test translation endpoint:**

Create `attack.txt`:
```
POST http://localhost:8000/api/v1/translate-audio
Content-Type: multipart/form-data; boundary=----Boundary
@test_audio.wav

------Boundary
Content-Disposition: form-data; name="source_lang"

ja
------Boundary
Content-Disposition: form-data; name="target_lang"

en
------Boundary
Content-Disposition: form-data; name="stream"

false
------Boundary--
```

**Run load test:**
```bash
vegeta attack -duration=60s -rate=5 -targets=attack.txt | vegeta report
```

### Using Locust

**Install:**
```bash
pip install locust
```

**Create `locustfile.py`:**
```python
from locust import HttpUser, task, between

class TranslationUser(HttpUser):
    wait_time = between(1, 3)
    
    @task
    def health_check(self):
        self.client.get("/health")
    
    @task(3)
    def translate_audio(self):
        files = {"audio": open("test_audio.wav", "rb")}
        data = {
            "source_lang": "ja",
            "target_lang": "en",
            "stream": "false"
        }
        
        self.client.post(
            "/api/v1/translate-audio",
            files=files,
            data=data
        )
```

**Run load test:**
```bash
locust -f locustfile.py --host http://localhost:8000
```

Then open http://localhost:8089 and configure:
- Number of users: 10
- Spawn rate: 2 users/second

---

## Test Utilities

### SSE Client Decoder

**Test the decoder:**

```bash
# Test with file
python sse_client_decoder.py --file test_output.sse --output decoded.pcm

# Test with stdin
cat test_output.sse | python sse_client_decoder.py --stdin --output decoded.pcm
```

### Metadata Extraction Script

**Create `extract_metadata.sh`:**
```bash
#!/bin/bash

SSE_FILE=$1

if [ -z "$SSE_FILE" ]; then
    echo "Usage: $0 <sse_file>"
    exit 1
fi

echo "Extracting metadata from: $SSE_FILE"
echo ""

# Extract and parse metadata
METADATA=$(grep -A 1 "^event: metadata$" "$SSE_FILE" | grep "^data: " | sed 's/^data: //')

if [ -n "$METADATA" ]; then
    echo "Transcription:"
    echo "$METADATA" | jq -r '.transcription'
    echo ""
    
    echo "Translation:"
    echo "$METADATA" | jq -r '.translation'
    echo ""
    
    echo "Languages:"
    echo "  Source: $(echo "$METADATA" | jq -r '.source_language')"
    echo "  Target: $(echo "$METADATA" | jq -r '.target_language')"
    echo ""
    
    echo "Processing Times:"
    echo "  ASR: $(echo "$METADATA" | jq -r '.processing_time.asr_ms')ms"
    echo "  Translation: $(echo "$METADATA" | jq -r '.processing_time.translation_ms')ms"
else
    echo "No metadata found"
fi
```

**Usage:**
```bash
chmod +x extract_metadata.sh
./extract_metadata.sh output.sse
```

### Audio Validation Script

**Create `validate_audio.sh`:**
```bash
#!/bin/bash

AUDIO_FILE=$1

if [ -z "$AUDIO_FILE" ]; then
    echo "Usage: $0 <audio_file>"
    exit 1
fi

echo "Validating audio file: $AUDIO_FILE"
echo ""

# Check file exists
if [ ! -f "$AUDIO_FILE" ]; then
    echo "❌ File not found"
    exit 1
fi

# Check file size
SIZE=$(stat -f%z "$AUDIO_FILE" 2>/dev/null || stat -c%s "$AUDIO_FILE")
echo "File size: $((SIZE / 1024))KB"

# Check audio properties with ffprobe
echo ""
echo "Audio properties:"
ffprobe -v quiet -print_format json -show_format -show_streams "$AUDIO_FILE" | jq '{
  duration: .format.duration,
  size: .format.size,
  bit_rate: .format.bit_rate,
  codec: .streams[0].codec_name,
  sample_rate: .streams[0].sample_rate,
  channels: .streams[0].channels
}'

# Validate constraints
DURATION=$(ffprobe -v quiet -show_entries format=duration -of default=noprint_wrappers=1:nokey=1 "$AUDIO_FILE")
DURATION_INT=${DURATION%.*}

if [ "$DURATION_INT" -gt 300 ]; then
    echo ""
    echo "⚠️  Warning: Audio duration ($DURATION_INT s) exceeds maximum (300s)"
else
    echo ""
    echo "✅ Audio file is valid"
fi
```

**Usage:**
```bash
chmod +x validate_audio.sh
./validate_audio.sh test_audio.wav
```

---

## Automated Testing

### Unit Tests with pytest

**Create `tests/test_api.py`:**
```python
import pytest
from fastapi.testclient import TestClient
from api.main import app

client = TestClient(app)

def test_health_check():
    """Test health endpoint"""
    response = client.get("/health")
    assert response.status_code == 200
    
    data = response.json()
    assert data["status"] in ["healthy", "degraded"]
    assert "services" in data
    assert "asr" in data["services"]
    assert "translation" in data["services"]
    assert "tts" in data["services"]

def test_translate_audio_missing_params():
    """Test translation with missing parameters"""
    response = client.post(
        "/api/v1/translate-audio",
        data={"source_lang": "ja"}
    )
    assert response.status_code == 422

def test_translate_audio_invalid_language():
    """Test translation with invalid language code"""
    with open("test_audio.wav", "rb") as f:
        response = client.post(
            "/api/v1/translate-audio",
            files={"audio": f},
            data={
                "source_lang": "xyz",
                "target_lang": "en",
                "stream": False
            }
        )
    assert response.status_code == 400
```

**Run tests:**
```bash
pytest tests/ -v
```

### Integration Tests

**Create `tests/test_integration.py`:**
```python
import pytest
import httpx
import base64

@pytest.mark.asyncio
async def test_full_translation_pipeline():
    """Test complete translation pipeline"""
    url = "http://localhost:8000/api/v1/translate-audio"
    
    with open("test_audio.wav", "rb") as f:
        files = {"audio": f}
        data = {
            "source_lang": "ja",
            "target_lang": "en",
            "speaker_gender": "female",
            "stream": False
        }
        
        async with httpx.AsyncClient(timeout=300.0) as client:
            response = await client.post(url, files=files, data=data)
    
    # Validate response
    assert response.status_code == 200
    assert response.headers["content-type"] == "audio/pcm"
    
    # Validate headers
    assert "X-Transcription" in response.headers
    assert "X-Translation" in response.headers
    assert "X-Processing-Time" in response.headers
    
    # Decode metadata
    transcription = base64.b64decode(
        response.headers["X-Transcription"]
    ).decode('utf-8')
    translation = base64.b64decode(
        response.headers["X-Translation"]
    ).decode('utf-8')
    
    assert len(transcription) > 0
    assert len(translation) > 0
    
    # Validate audio
    assert len(response.content) > 0
    print(f"Audio size: {len(response.content)} bytes")
```

**Run integration tests:**
```bash
pytest tests/test_integration.py -v -s
```

---

## CI/CD Integration

### GitHub Actions Workflow

**Create `.github/workflows/test.yml`:**
```yaml
name: Test Audio Translation API

on:
  push:
    branches: [ main, develop ]
  pull_request:
    branches: [ main ]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v3
    
    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.10'
    
    - name: Install system dependencies
      run: |
        sudo apt-get update
        sudo apt-get install -y ffmpeg
    
    - name: Install Python dependencies
      run: |
        python -m pip install --upgrade pip
        pip install -r requirements.txt
        pip install pytest pytest-asyncio
    
    - name: Run health check
      run: |
        python main.py &
        sleep 10
        curl http://localhost:8000/health
    
    - name: Run unit tests
      run: pytest tests/ -v
    
    - name: Run integration tests
      run: pytest tests/test_integration.py -v
```

### Docker Testing

**Create `Dockerfile.test`:**
```dockerfile
FROM python:3.10

# Install system dependencies
RUN apt-get update && apt-get install -y \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
RUN pip install pytest pytest-asyncio

# Copy application
COPY . .

# Run tests
CMD ["pytest", "tests/", "-v"]
```

**Build and run:**
```bash
docker build -f Dockerfile.test -t translation-api-test .
docker run translation-api-test
```

---

## Troubleshooting Tests

### Common Test Failures

#### Test Timeout

**Error:** `httpx.TimeoutException: Request timeout`

**Solution:**
- Increase timeout in test code
- Check server is running
- Verify models are loaded
- Use shorter test audio files

#### Invalid Audio Output

**Error:** Audio file created but unplayable

**Solution:**
- Verify ffmpeg parameters: `-f f32le -ar 24000 -ac 1`
- Check audio decoder script
- Ensure SSE format is correct
- Verify Cartesia API key is valid

#### Service Not Ready

**Error:** Health check shows services not ready

**Solution:**
- Wait longer for model loading
- Check model paths in config
- Verify GPU availability
- Check logs for loading errors

#### SSE Format Error

**Error:** Cannot parse SSE stream

**Solution:**
- Use `-N` flag with curl
- Save stream to file instead of stdout
- Validate SSE format with `head` command
- Check for binary data in output

---

## Test Reports

### Generate Test Report

**Create comprehensive test report:**

```bash
#!/bin/bash

REPORT_FILE="test_report_$(date +%Y%m%d_%H%M%S).txt"

echo "==================================" > $REPORT_FILE
echo "Audio Translation API - Test Report" >> $REPORT_FILE
echo "Generated: $(date)" >> $REPORT_FILE
echo "==================================" >> $REPORT_FILE
echo "" >> $REPORT_FILE

# Health check
echo "1. Health Check" >> $REPORT_FILE
curl -s http://localhost:8000/health | jq >> $REPORT_FILE
echo "" >> $REPORT_FILE

# API tests
echo "2. API Translation Test" >> $REPORT_FILE
START=$(date +%s)
curl -s -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@test_audio.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "stream=false" \
  --output test_report_audio.pcm \
  -w "Status: %{http_code}\nTime: %{time_total}s\n" >> $REPORT_FILE
END=$(date +%s)
echo "Total time: $((END - START))s" >> $REPORT_FILE
echo "" >> $REPORT_FILE

# Audio validation
echo "3. Audio Output Validation" >> $REPORT_FILE
ls -lh test_report_audio.pcm >> $REPORT_FILE
ffprobe -v quiet test_report_audio.pcm >> $REPORT_FILE 2>&1
echo "" >> $REPORT_FILE

echo "Test report saved to: $REPORT_FILE"
cat $REPORT_FILE
```

---

## Summary

This testing guide covers:

✅ **Quick tests** - Health check and basic translation  
✅ **Integration tests** - Full pipeline validation  
✅ **API tests** - All endpoints and error cases  
✅ **Service tests** - Individual component validation  
✅ **Performance tests** - Latency and throughput  
✅ **Load tests** - Concurrent request handling  
✅ **Automated tests** - pytest and CI/CD  

For additional support, see the main [README.md](../README.md) and [API Integration Guide](README_CLIENT.md).

---

**Happy testing! 🧪**
