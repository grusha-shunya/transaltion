# Chat Audio Endpoint Documentation

## Overview

The `/api/v1/chat-audio` endpoint enables natural conversation with an LLM-powered agent through audio. Unlike the translation endpoint, this endpoint:

- Accepts audio input from the client
- Transcribes it using ASR
- Generates a conversational response using LLM (Groq)
- Synthesizes the response in the **same language** as the input
- Returns the audio response via SSE streaming

## Endpoint

```
POST /api/v1/chat-audio
```

## Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `audio` | File | Yes | Audio file (wav, mp3, m4a, flac, webm) |
| `source_lang` | String | Yes | ISO language code (e.g., 'ja', 'en', 'hi') |
| `speaker_gender` | String | No | TTS voice gender: 'male' or 'female' (default: 'female') |
| `session_id` | String | No | Session ID for conversation tracking |
| `agent_name` | String | No | Agent name for session initialization |
| `client_name` | String | No | Client name for session initialization |
| `stream` | Boolean | No | Enable streaming (default: true) |

## Response Format (SSE Stream)

The endpoint returns a Server-Sent Events (SSE) stream with the following events:

### 1. `processing_start`
```json
{
  "status": "processing",
  "stage": "started",
  "request_id": "uuid"
}
```

### 2. `transcription`
What the client said (ASR result)
```json
{
  "transcription": "Hello, I need help with my account",
  "detected_language": "en",
  "source_language": "en",
  "processing_time_ms": 984
}
```

### 3. `llm_response`
What the agent responds (LLM-generated)
```json
{
  "llm_response": "Hello! I'd be happy to help you with your account. What specific issue are you experiencing?",
  "language": "en",
  "speaker_gender": "female",
  "processing_time_ms": 324
}
```

### 4. Audio Chunks
Base64-encoded PCM audio data (multiple chunks)
```
data: <base64_audio_chunk>
```

### 5. `done`
Completion event
```json
{
  "status": "complete",
  "total_audio_chunks": 17,
  "total_audio_bytes": 213992,
  "processing_times": {
    "asr_ms": 984,
    "llm_ms": 324
  }
}
```

## Audio Format

### Streaming Mode (stream=true)
- **Output format**: PCM Float32 Little Endian (raw)
- **Sample rate**: 24000 Hz
- **Channels**: 1 (mono)
- **Encoding**: Base64-encoded chunks in SSE stream

### Non-Streaming Mode (stream=false)
- **Output format**: WAV (with proper headers)
- **Sample rate**: 24000 Hz
- **Channels**: 1 (mono)
- **Container**: Standard WAV file format
- **Playable directly** with any audio player

To play the streaming output audio (after decoding base64):
```bash
ffplay -f f32le -ar 24000 -ac 1 output.pcm
```

To play the non-streaming output (WAV file):
```bash
ffplay output.wav
# or any audio player
vlc output.wav
```

## Session Management

When a `session_id` is provided:
- Both the client's transcription and agent's LLM response are stored in Redis
- Conversation history is retrieved and used as context for LLM responses
- Background analytics (summaries, sentiment, etc.) are generated automatically

### Session Storage
- Client message stored as `speaker="client"`
- Agent response stored as `speaker="agent"`
- Both use the same `source_lang` (no translation)

## Pipeline Flow

```
Audio Input
    ↓
ASR (Speech-to-Text)
    ↓
LLM (Conversational Response)
    ↓
TTS (Text-to-Speech, same language)
    ↓
Audio Output (Streaming)
```

## Example Usage

### Python with requests

```python
import requests

# Prepare request
url = "http://localhost:8000/api/v1/chat-audio"
files = {'audio': open('client_audio.wav', 'rb')}
data = {
    'source_lang': 'en',
    'speaker_gender': 'female',
    'session_id': 'session-123',
    'stream': 'true'
}

# Stream response
response = requests.post(url, files=files, data=data, stream=True)

for line in response.iter_lines(decode_unicode=True):
    if line.startswith('data:'):
        print(line)
```

### Using the test script

```bash
# Test with an audio file (streaming mode)
python test_chat_endpoint.py audio.wav en

# Test with Japanese (streaming mode)
python test_chat_endpoint.py audio_ja.wav ja

# Test WAV output (non-streaming mode)
python test_wav_output.py audio.wav

# Test with custom API URL
python test_chat_endpoint.py audio.wav en http://your-api-url:8000
```

## Differences from Translation Endpoint

| Feature | Translation Endpoint | Chat Endpoint |
|---------|---------------------|---------------|
| Purpose | Translate speech | Conversational agent |
| Pipeline | ASR → Translation → TTS | ASR → LLM → TTS |
| Output Language | Target language (different) | Same as input |
| Response Source | Translation model | LLM (Groq) |
| Use Case | Language barrier | Customer service chat |

## Supported Languages

All languages supported by:
- Whisper ASR model (100+ languages)
- Cartesia TTS (40+ languages)

Common examples:
- 🇬🇧 English (en)
- 🇯🇵 Japanese (ja)
- 🇮🇳 Hindi (hi)
- 🇪🇸 Spanish (es)
- 🇫🇷 French (fr)
- 🇩🇪 German (de)
- 🇨🇳 Chinese (zh)
- And many more...

## Error Handling

### Error Event
If an error occurs during processing:
```json
{
  "status": "error",
  "error": "Error message",
  "error_type": "ValueError"
}
```

### HTTP Errors
- `400 Bad Request`: Invalid parameters
- `500 Internal Server Error`: Processing error

## Performance

Typical response times for a 5-second audio:

| Stage | Time |
|-------|------|
| ASR | ~1.0s |
| LLM | ~0.3-1.0s |
| TTS | ~3-4s (streaming) |
| **Total** | ~5-6s |

Benefits of SSE streaming:
- User sees transcription immediately (~1s)
- User sees LLM response text (~1.3-2s)
- Audio starts playing as it generates

## LLM Configuration

The endpoint uses Groq's LLM service (configured in `config.yaml`):

```yaml
groq:
  api_key: "your-groq-api-key"
  model: "llama-3.1-8b-instant"
```

The LLM is prompted to act as a helpful customer service agent for Rakuten, providing:
- Empathetic and professional responses
- Context-aware conversation
- Natural, conversational tone

## Session Analytics

When using sessions, the LLM processor automatically generates:
- Conversation summaries (client & agent perspectives)
- Sentiment analysis
- Support ticket recommendations
- Upselling opportunities
- Performance metrics
- And more...

Access these via the session API endpoints.

## Example Conversation Flow

```
Client (Audio): "My internet is not working"
    ↓ [ASR]
Client (Text): "My internet is not working"
    ↓ [LLM]
Agent (Text): "I'm sorry to hear that. Let me help you troubleshoot. 
               Can you tell me if any lights are on on your modem?"
    ↓ [TTS]
Agent (Audio): [Synthesized speech]
```

Next turn:
```
Client (Audio): "Yes, the power light is on but the internet light is off"
    ↓ [ASR with conversation history]
Client (Text): "Yes, the power light is on but the internet light is off"
    ↓ [LLM with context]
Agent (Text): "Thank you for checking. It sounds like a connection issue. 
               Let's try restarting your modem. Can you unplug it for 30 seconds?"
    ↓ [TTS]
Agent (Audio): [Synthesized speech]
```

## Integration with Existing Features

The chat endpoint integrates seamlessly with:
- ✅ Session management (Redis storage)
- ✅ Background LLM analytics
- ✅ Audio processing pipeline
- ✅ TTS voice selection (gender-based)
- ✅ Multi-language support
- ✅ SSE streaming

## Notes

- The endpoint is designed for conversational AI applications
- LLM responses are generated based on conversation context
- Both client and agent messages are stored with `speaker` labels
- The LLM is instructed to respond in English, but can adapt based on context
- Session tracking enables multi-turn conversations with context

## Future Enhancements

Potential improvements:
- [ ] Add conversation memory/summarization
- [ ] Support custom system prompts
- [ ] Add emotion control for TTS
- [ ] Implement conversation branching
- [ ] Add voice activity detection
- [ ] Support for multi-speaker scenarios
