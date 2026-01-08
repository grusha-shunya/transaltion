# Testing the Chat Audio Endpoint

This guide provides instructions for testing the new `/api/v1/chat-audio` endpoint.

## Prerequisites

1. **Ensure API is running:**
```bash
cd /home/ubuntu/ASR-Translation-TTS
python main.py
```

The API should start on `http://localhost:8000`

2. **Verify services are initialized:**
Check the logs for:
- ✅ ASR service loaded
- ✅ Translation service loaded
- ✅ TTS service loaded
- ✅ Audio processor initialized
- ✅ Session manager initialized
- ✅ Groq client initialized
- ✅ LLM processor started

## Quick Test

### Option 1: Using the test script (Recommended)

```bash
# Test with the sample audio file (Japanese)
python test_chat_endpoint.py 0024_001_telephone_11.wav ja

# Test with English audio
python test_chat_endpoint.py your_audio.wav en

# Test with Hindi audio
python test_chat_endpoint.py your_audio.wav hi
```

**Expected Output:**
```
🎤 Testing Chat Endpoint
   Audio file: 0024_001_telephone_11.wav
   Language: ja
   Endpoint: http://localhost:8000/api/v1/chat-audio
------------------------------------------------------------
📤 Sending request...
✅ Connection established, receiving SSE stream...

📨 Event: processing_start
📨 Event: transcription
   🗣️  Client said: [transcribed text in Japanese]
   ⏱️  ASR time: 1234ms
📨 Event: llm_response
   🤖 Agent responds: [LLM response]
   ⏱️  LLM time: 456ms
   🔊 Received 5 audio chunks...
   🔊 Received 10 audio chunks...
   🔊 Received 15 audio chunks...
📨 Event: done
   ✅ Complete: 17 chunks, 213992 bytes
   ⏱️  Total processing breakdown:
      - ASR: 1234ms
      - LLM: 456ms

============================================================
📊 Summary:
   Client: "[transcribed text]"
   Agent: "[LLM response]"
   Audio chunks received: 17
   💾 Saved audio to: chat_response_output.pcm
   ℹ️  Play with: ffplay -f f32le -ar 24000 -ac 1 chat_response_output.pcm

✅ Test completed successfully!
```

### Option 2: Using curl

```bash
# Simple test
curl -X POST http://localhost:8000/api/v1/chat-audio \
  -F "audio=@0024_001_telephone_11.wav" \
  -F "source_lang=ja" \
  -F "speaker_gender=female" \
  -F "stream=true" \
  -N

# With session tracking
curl -X POST http://localhost:8000/api/v1/chat-audio \
  -F "audio=@0024_001_telephone_11.wav" \
  -F "source_lang=en" \
  -F "speaker_gender=female" \
  -F "session_id=test-session-123" \
  -F "client_name=John Doe" \
  -F "agent_name=AI Assistant" \
  -F "stream=true" \
  -N
```

### Option 3: Using Python requests

```python
import requests

url = "http://localhost:8000/api/v1/chat-audio"

# Prepare request
files = {'audio': open('0024_001_telephone_11.wav', 'rb')}
data = {
    'source_lang': 'ja',
    'speaker_gender': 'female',
    'session_id': 'test-123',
    'stream': 'true'
}

# Send request with streaming
response = requests.post(url, files=files, data=data, stream=True)

# Process SSE stream
for line in response.iter_lines(decode_unicode=True):
    if line:
        print(line)
```

## Detailed Testing Scenarios

### Test 1: Basic Functionality
**Objective:** Verify the endpoint works end-to-end

```bash
python test_chat_endpoint.py 0024_001_telephone_11.wav ja
```

**Expected:**
- ✅ Audio is transcribed
- ✅ LLM generates a response
- ✅ TTS audio is returned
- ✅ All events are received in order

### Test 2: Session Tracking
**Objective:** Test conversation context

```bash
# First request
curl -X POST http://localhost:8000/api/v1/chat-audio \
  -F "audio=@audio1.wav" \
  -F "source_lang=en" \
  -F "session_id=conv-123" \
  -F "stream=true" \
  -N

# Second request (should have context from first)
curl -X POST http://localhost:8000/api/v1/chat-audio \
  -F "audio=@audio2.wav" \
  -F "source_lang=en" \
  -F "session_id=conv-123" \
  -F "stream=true" \
  -N
```

**Expected:**
- ✅ Second response uses context from first
- ✅ Both transcriptions stored in Redis
- ✅ LLM analytics generated in background

### Test 3: Different Languages

```bash
# English
python test_chat_endpoint.py audio_en.wav en

# Japanese
python test_chat_endpoint.py audio_ja.wav ja

# Hindi
python test_chat_endpoint.py audio_hi.wav hi

# Spanish
python test_chat_endpoint.py audio_es.wav es
```

**Expected:**
- ✅ Transcription in correct language
- ✅ LLM responds appropriately
- ✅ TTS generates audio in same language

### Test 4: Gender Voice Selection

```bash
# Female voice
curl -X POST http://localhost:8000/api/v1/chat-audio \
  -F "audio=@audio.wav" \
  -F "source_lang=en" \
  -F "speaker_gender=female" \
  -N

# Male voice
curl -X POST http://localhost:8000/api/v1/chat-audio \
  -F "audio=@audio.wav" \
  -F "source_lang=en" \
  -F "speaker_gender=male" \
  -N
```

**Expected:**
- ✅ Different TTS voices used
- ✅ Audio quality consistent

## Playing the Output Audio

After running the test, you'll get a `chat_response_output.pcm` file.

### Using ffplay (recommended)
```bash
ffplay -f f32le -ar 24000 -ac 1 chat_response_output.pcm
```

### Convert to WAV for easier playback
```bash
ffmpeg -f f32le -ar 24000 -ac 1 -i chat_response_output.pcm chat_response_output.wav
```

Then play:
```bash
ffplay chat_response_output.wav
# or
vlc chat_response_output.wav
```

## Checking Session Data

If you used a session ID, check the stored data:

```bash
# Get session info
curl http://localhost:8000/api/v1/sessions/test-session-123

# Get transcriptions
curl http://localhost:8000/api/v1/sessions/test-session-123/transcriptions

# Get analytics (after LLM processor runs)
curl http://localhost:8000/api/v1/sessions/test-session-123/insights
```

## Troubleshooting

### Issue: "Connection refused"
**Solution:** Make sure the API is running:
```bash
python main.py
```

### Issue: "ASR service not initialized"
**Solution:** Check if models are downloaded and paths in `config.yaml` are correct:
```yaml
asr:
  model_path: "/home/ubuntu/ASR-Translation-TTS/models/medasr-v3-ct2"
  hindi_model_path: "/home/ubuntu/ASR-Translation-TTS/models/whisper-hinglish-v3-turbo-merged-v2-ct2"
```

### Issue: "Language not supported"
**Solution:** Check `source_lang` is a valid ISO code. Common codes:
- en (English)
- ja (Japanese)
- hi (Hindi)
- es (Spanish)
- fr (French)
- de (German)
- zh (Chinese)

### Issue: "LLM error" or timeout
**Solution:** Check Groq API key in `config.yaml`:
```yaml
groq:
  api_key: "your-groq-api-key"
  model: "llama-3.1-8b-instant"
```

### Issue: No audio output
**Solution:** Check TTS service logs. Verify Cartesia API key:
```yaml
tts:
  api_key: "your-cartesia-api-key"
```

### Issue: Poor quality responses
**Solution:** 
- Try with longer/clearer audio
- Check if audio file is properly formatted
- Verify language setting matches audio content

## Comparing with Translation Endpoint

To understand the difference, test both:

```bash
# Translation endpoint (translates to different language)
curl -X POST http://localhost:8000/api/v1/translate-audio \
  -F "audio=@audio.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "stream=true" \
  -N

# Chat endpoint (LLM conversation in same language)
curl -X POST http://localhost:8000/api/v1/chat-audio \
  -F "audio=@audio.wav" \
  -F "source_lang=ja" \
  -F "stream=true" \
  -N
```

**Differences:**
- Translation: Returns translated version of input
- Chat: Returns conversational response from LLM

## Performance Benchmarks

Expected processing times (5-second audio):

| Stage | Time | Notes |
|-------|------|-------|
| ASR | ~1.0s | GPU-accelerated |
| LLM | ~0.3-1.0s | Depends on response length |
| TTS | ~3-4s | Streaming |
| **Total** | ~5-6s | Progressive feedback |

## Integration Testing

### Test with Frontend
If using the frontend demo:

```bash
cd frontend-demo
npm install
npm run dev
```

Then modify the frontend to use `/api/v1/chat-audio` instead of `/api/v1/translate-audio`.

### Test with Postman
1. Import the endpoint as POST request
2. Set form-data with:
   - `audio` (file)
   - `source_lang` (text)
   - `speaker_gender` (text)
   - `stream` (text: "true")
3. Send request
4. View SSE stream in response

## Automated Testing

Create a test suite:

```python
# test_chat_integration.py
import pytest
import requests

def test_chat_endpoint_basic():
    url = "http://localhost:8000/api/v1/chat-audio"
    files = {'audio': open('test.wav', 'rb')}
    data = {'source_lang': 'en', 'stream': 'false'}
    
    response = requests.post(url, files=files, data=data)
    assert response.status_code == 200

def test_chat_endpoint_streaming():
    url = "http://localhost:8000/api/v1/chat-audio"
    files = {'audio': open('test.wav', 'rb')}
    data = {'source_lang': 'en', 'stream': 'true'}
    
    response = requests.post(url, files=files, data=data, stream=True)
    assert response.status_code == 200
    
    events = []
    for line in response.iter_lines(decode_unicode=True):
        if line.startswith('event:'):
            events.append(line.split(':')[1].strip())
    
    assert 'processing_start' in events
    assert 'transcription' in events
    assert 'llm_response' in events
    assert 'done' in events
```

Run with:
```bash
pytest test_chat_integration.py -v
```

## Success Criteria

A successful test should show:
- ✅ All services initialize
- ✅ Audio is transcribed correctly
- ✅ LLM generates relevant response
- ✅ TTS produces clear audio
- ✅ SSE events arrive in order
- ✅ Session data is stored (if session_id provided)
- ✅ No errors in logs

## Next Steps

After successful testing:
1. Deploy to production environment
2. Configure proper API keys in environment variables
3. Set up monitoring and logging
4. Add rate limiting if needed
5. Update frontend to use the new endpoint
6. Document for end users
