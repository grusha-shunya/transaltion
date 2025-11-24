# Testing Guide - Audio Translation API

## Overview

This guide covers testing the Audio Translation API with emphasis on the new **progressive SSE streaming** feature.

## Test Scripts Available

### 1. Progressive SSE Test (Recommended)
**File:** `test_progressive_sse.py`

Shows real-time event reception with timing:
```bash
python test_progressive_sse.py 0024_001_telephone_11.wav
```

**Output:**
```
[0.10s] ✓ Processing Started
[1.05s] ✓ Transcription Complete
        Text: 僕は朝は卵豆腐とあとサラダ
[1.23s] ✓ Translation Complete  
        Text: I'll have some egg tofu...
[4.85s] ✅ Complete!
```

### 2. Complete SSE Test
**File:** `test_sse_streaming.sh`

Full integration test with audio decoding:
```bash
./test_sse_streaming.sh
```

Tests:
- Health check
- Progressive SSE events
- Audio chunk reception
- PCM decoding
- WAV conversion

### 3. Memory Leak Test
**File:** `test_memory_leak.sh`

Tests memory usage over multiple requests:
```bash
./test_memory_leak.sh 0024_001_telephone_11.wav 50
```

### 4. Cartesia TTS Test
**File:** `test_cartesia_tts.py`

Direct Cartesia API testing:
```bash
python test_cartesia_tts.py --test-sse
```

## Quick Start Testing

### 1. Start the API
```bash
python main.py
```

### 2. Check Health
```bash
curl http://localhost:8000/health | python -m json.tool
```

Expected response:
```json
{
  "status": "ready",
  "services": {
    "asr": "ready",
    "translation": "ready",
    "tts": "ready",
    "audio_processor": "ready"
  },
  "models_loaded": true,
  "gpu_available": true
}
```

### 3. Test Progressive SSE
```bash
python test_progressive_sse.py 0024_001_telephone_11.wav
```

You should see:
- ✅ Processing started (~0.1s)
- ✅ Transcription received (~1s)
- ✅ Translation received (~1.2s)
- ✅ Audio chunks streaming (~1.2-5s)
- ✅ Complete

## API Endpoints

### POST `/api/v1/translate-audio`

**Parameters:**
- `audio`: Audio file (wav, mp3, m4a, flac, webm, ogg)
- `source_lang`: ISO language code (e.g., "ja", "en", "hi")
- `target_lang`: ISO language code
- `speaker_gender`: "male" or "female" (default: "female")
- `stream`: true/false (default: true)

**Response (stream=true):**
- Media type: `text/event-stream`
- Progressive events:
  1. `processing_start` - Pipeline started
  2. `transcription` - ASR result
  3. `translation` - Translation result  
  4. Audio chunks (base64)
  5. `done` - Complete

**Response (stream=false):**
- Media type: `audio/pcm`
- Complete audio file
- Metadata in headers

### GET `/health`

Check service status.

## Progressive SSE Testing

### Manual curl Test

```bash
curl -N -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@audio.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "speaker_gender=female" \
  -F "stream=true"
```

Expected output:
```
event: processing_start
data: {"status": "processing", "stage": "started", "request_id": "..."}

event: transcription
data: {"transcription": "...", "processing_time_ms": 984, ...}

event: translation
data: {"translation": "...", "processing_time_ms": 144, ...}

data: dHdlRXVhbmx2N3l4...
data: T3FlRXVhbmx2N3l4...
...

event: done
data: {"status": "complete", ...}
```

### Python Test with Timing

```bash
python test_progressive_sse.py audio.wav -s ja -t en -g female
```

Shows:
- Exact timing of each event
- Processing time per stage
- User experience improvement calculation
- Audio saved to file

### Save and Decode

```bash
# Save SSE stream
curl -N -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@audio.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "speaker_gender=female" \
  -F "stream=true" \
  --output output.sse

# Extract transcription
grep -A 1 "event: transcription" output.sse | grep "data:" | sed 's/data: //' | python -m json.tool

# Extract translation  
grep -A 1 "event: translation" output.sse | grep "data:" | sed 's/data: //' | python -m json.tool

# Decode audio
python sse_client_decoder.py --file output.sse --output audio.pcm

# Play audio
ffplay -f f32le -ar 24000 -ac 1 audio.pcm
```

## Frontend Testing

### 1. Start Frontend
```bash
cd frontend-demo
npm install
npm run dev
```

### 2. Open Browser
Navigate to `http://localhost:5173`

### 3. Test Progressive Updates
1. Select languages (e.g., Japanese → English)
2. Select speaker gender
3. Start recording
4. Speak in source language
5. Stop recording
6. Watch for progressive updates:
   - Status shows "Transcribing..."
   - Transcription appears (~1s)
   - Status shows "Translating..."
   - Translation appears (~1.2s)
   - Status shows "Generating audio..."
   - Audio plays or buffers

## Language Testing

Test different language pairs:

```bash
# Japanese to English
python test_progressive_sse.py audio.wav -s ja -t en

# English to Hindi
python test_progressive_sse.py audio.wav -s en -t hi

# Spanish to French
python test_progressive_sse.py audio.wav -s es -t fr
```

## Gender Testing

Test male and female voices:

```bash
# Female voice (default)
python test_progressive_sse.py audio.wav -s ja -t en -g female

# Male voice
python test_progressive_sse.py audio.wav -s ja -t en -g male
```

## Performance Testing

### Memory Leak Test
```bash
# 50 requests
./test_memory_leak.sh audio.wav 50

# 100 requests (more thorough)
./test_memory_leak.sh audio.wav 100 0.3
```

Expected: Memory growth < 50MB

### Load Test (Manual)
```bash
# Send concurrent requests
for i in {1..10}; do
    curl -N -X POST "http://localhost:8000/api/v1/translate-audio" \
        -F "audio=@audio.wav" \
        -F "source_lang=ja" \
        -F "target_lang=en" \
        -F "stream=true" \
        --output "output_${i}.sse" &
done
wait
```

## Troubleshooting

### No transcription event received
- Check API logs for ASR errors
- Verify source language is supported
- Ensure audio file is valid

### No translation event received
- Check if transcription succeeded
- Verify target language is supported
- Check language mapping

### No audio chunks received
- Check TTS service logs
- Verify Cartesia API key is valid
- Check voice configuration for language

### Memory issues
- Run memory leak test
- Check logs for memory warnings
- Verify GC is being called

## Expected Timings

For typical 5-second audio file:

| Stage | Time | Event |
|-------|------|-------|
| Upload | 0.1s | `processing_start` |
| ASR | 1.0s | `transcription` |
| Translation | 1.2s | `translation` |
| TTS Complete | 5.0s | `done` |

**Total:** ~5 seconds, but user sees first results in just 1 second!

## Integration Testing

### Test All Features
```bash
# 1. Health check
curl http://localhost:8000/health

# 2. Progressive streaming
python test_progressive_sse.py audio.wav

# 3. Non-streaming mode
curl -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@audio.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "stream=false" \
  --output audio.pcm

# 4. Frontend
cd frontend-demo && npm run dev
```

## Automated Testing

Create a test suite:

```bash
#!/bin/bash
# Full test suite

echo "Running Audio Translation API Test Suite"
echo ""

# Test 1: Health
echo "1. Health Check..."
curl -s http://localhost:8000/health | python -m json.tool

# Test 2: Progressive SSE
echo ""
echo "2. Progressive SSE Test..."
python test_progressive_sse.py 0024_001_telephone_11.wav

# Test 3: Memory
echo ""
echo "3. Memory Leak Test..."
./test_memory_leak.sh 0024_001_telephone_11.wav 20

echo ""
echo "✅ All tests complete!"
```

## Performance Benchmarks

Expected performance (GPU-enabled):
- ASR: 800-1200ms (for 5s audio)
- Translation: 100-200ms
- TTS: 3-4s (streaming)
- Total: 4-5s
- First feedback: ~1s ✨

## Success Criteria

✅ All SSE events received in order
✅ Transcription appears in < 2s
✅ Translation appears in < 3s
✅ Audio plays correctly
✅ No memory leaks over 50 requests
✅ GPU is utilized (if available)
✅ Logs are structured and complete

## Next Steps

After successful testing:
1. Deploy to production
2. Set up monitoring
3. Configure auto-scaling
4. Add caching layer
5. Implement rate limiting
