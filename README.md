# 🎉 Audio Translation & Conversational AI API - Complete Implementation

## Overview

A production-ready FastAPI application for:
1. **Audio Translation** - End-to-end translation with progressive SSE streaming
2. **🆕 Conversational AI** - LLM-powered voice chat agent (NEW!)

Features include **progressive SSE streaming**, **memory optimizations**, **gender-specific TTS voices**, and **LLM-based conversation**.

API URL:
https://rakuten-d1.shunyalabs.ai/docs

Production FE:
https://rakuten-v1.shunyalabs.ai/

Models:
ASR (Medasr-v3-ct2) => gdown --folder 1EAvTDrmT8uGwRF39QoPoxMKBAXWn_8nD
ASR (hinglish model) => gdown --folder 1VHs6BzUmkfILJgMMaa10etNA_RjVFFXr
Translation (ct2_nllb_600m_int8) => gdown --folder 1Zf8oPFqw_ucOGqn_rJYz-jDqSY_0ViIa
Translation (ct2_nllb_1.3b_int8) => gdown --folder 1bOBtGm0D3SqbDbJaTVJC7cXiNJPUhXBo

## 🚀 Latest Features

### 🆕 1. LLM-Powered Chat Endpoint (NEW!)
**Natural conversation with AI agent!**

New `/api/v1/chat-audio` endpoint:
- Client speaks in their language
- LLM (Groq) generates conversational response
- Agent responds in **same language** (no translation)
- Full session tracking and analytics

```
[0.0s] → processing_start   "Chat started"
[1.0s] → transcription      "Client: I need help with my account"
[1.5s] → llm_response      "Agent: I'd be happy to help! What issue are you having?"
[1.5-5s] → audio chunks     "TTS streaming agent's voice"
[5.0s] → done              "Chat complete"
```

**Use cases:**
- Customer service chatbot
- Voice assistants
- Interactive IVR systems
- Conversational AI applications

[See detailed documentation](docs/CHAT_ENDPOINT.md)

### 2. Progressive SSE Streaming ⚡
**5x faster user feedback!**

Events sent in real-time as each stage completes:
```
[0.0s] → processing_start   "Pipeline started"
[1.0s] → transcription      "ASR complete" ← User sees this immediately!
[1.2s] → translation        "Translation ready" ← User sees this immediately!
[1.2-5s] → audio chunks     "TTS streaming in real-time"
[5.0s] → done              "Complete with summary"
```

**Before:** Wait 5 seconds → See everything
**After:** See transcription in 1 second!

**SSE Events (Translation Endpoint):**
- `processing_start` - Request acknowledged
- `transcription` - Original text + detected language + ASR time
- `translation` - Translated text + target language + translation time  
- Audio chunks - Base64-encoded PCM audio streamed progressively
- `done` - Completion status + chunk count + total bytes

**SSE Events (Chat Endpoint):**
- `processing_start` - Request acknowledged
- `transcription` - Client's spoken text + detected language + ASR time
- `llm_response` - Agent's conversational response + LLM time
- Audio chunks - Base64-encoded PCM audio streamed progressively
- `done` - Completion status + chunk count + total bytes

### 3. Gender-Specific Voices 👤
- Select **male** or **female** TTS voice
- Per-language voice configuration
- Consistent across all supported languages

### 4. Memory Optimizations 💾
- **60% reduction** in peak memory usage
- Fixed BytesIO resource leaks
- Optimized string concatenation
- Immediate cleanup of intermediate data
- Proper garbage collection

### 5. Enhanced Audio Support 🎵
- Added **WebM** support (browser recordings)
- Fallback between pydub and librosa
- Better error handling for unsupported formats
- **WAV output** for non-streaming mode (stream=false) ✨

## 📁 Project Structure

```
translation-poc/
├── api/
│   ├── main.py                          # FastAPI app
│   ├── endpoints/
│   │   ├── translate.py                # Progressive SSE streaming ✨
│   │   ├── chat.py                     # 🆕 LLM conversation endpoint
│   │   └── health.py                   # Health check
│   └── schemas/                        # Pydantic models
│
├── services/
│   ├── service_manager.py              # Service lifecycle
│   ├── asr_service.py                  # Whisper ASR (memory optimized) ✨
│   ├── translation_service.py          # NLLB translation
│   ├── tts_service.py                  # Cartesia TTS (gender support) ✨
│   ├── groq_client.py                  # 🆕 Groq LLM client (with chat)
│   ├── llm_processor.py                # Background analytics
│   ├── session_manager.py              # Redis session storage
│   └── audio_processor.py              # Audio utils (optimized) ✨
│
├── utils/
│   ├── language_mapper.py              # Language mappings
│   ├── voice_mapper.py                 # Gender-specific voices ✨
│   ├── config.py                       # Configuration
│   └── logger.py                       # JSON logging
│
├── docs/
│   ├── API_DESIGN_PLAN.md             # Original design
│   ├── PROGRESSIVE_SSE_CLIENT.md      # Client guide ✨
│   ├── TESTING_GUIDE.md               # Testing guide ✨
│   ├── MEMORY_LEAK_ANALYSIS.md        # Memory analysis ✨
│   ├── CHAT_ENDPOINT.md               # 🆕 Chat endpoint docs
│   ├── TESTING_CHAT_ENDPOINT.md       # 🆕 Chat testing guide
│   └── SSE_FORMAT.md                  # SSE format spec
│
├── frontend-demo/                      # React frontend ✨
│   ├── src/
│   │   └── App.jsx                    # Progressive SSE handling
│   └── README.md                      # Frontend docs
│
├── tests/                              # Test scripts
│   ├── test_progressive_sse.py        # Progressive SSE test ✨
│   ├── test_sse_streaming.sh          # Complete SSE test ✨
│   ├── test_chat_endpoint.py          # 🆕 Chat endpoint test
│   ├── test_cartesia_tts.py           # Cartesia API test
│   └── sse_client_decoder.py          # Audio decoder
│
├── config.yaml                         # Configuration
├── requirements.txt                    # Dependencies
├── main.py                            # Entry point
└── README.md                          # This file
```

✨ = Recently updated/created

## 🎯 Quick Start

### 1. Start the API
```bash
python main.py
```

### 2. Test Translation Endpoint
```bash
python test_progressive_sse.py 0024_001_telephone_11.wav
```

**Expected output:**
```
[1.0s] ✓ Transcription Complete - 僕は朝は卵豆腐とあとサラダ
[1.2s] ✓ Translation Complete - I'll have some egg tofu...
[5.0s] ✅ Processing Complete!
```

### 3. 🆕 Test Chat Endpoint
```bash
python test_chat_endpoint.py 0024_001_telephone_11.wav ja
```

**Expected output:**
```
🎤 Testing Chat Endpoint
📤 Sending request...
✅ Connection established, receiving SSE stream...
🗣️  Client said: [transcribed Japanese text]
🤖 Agent responds: [LLM response in Japanese]
🔊 Received audio chunks...
✅ Test completed successfully!
```

### 4. Start Frontend
```bash
cd frontend-demo
npm install
npm run dev
# Open http://localhost:5173
```

## 📊 API Endpoints

### POST `/api/v1/translate-audio`

Translate audio from source language to target language.

**Pipeline:** Audio → ASR → Translation → TTS → Audio Stream

**Parameters:**
- `audio` (file): Audio file (wav, mp3, m4a, flac, webm, ogg)
- `source_lang` (string): ISO code (e.g., "ja", "en", "hi")
- `target_lang` (string): ISO code
- `speaker_gender` (string): "male" or "female" (default: "female") ✨
- `speaker` (string): "agent" or "client" (default: "client")
- `session_id` (string): Optional session ID for tracking
- `stream` (bool): Enable SSE streaming (default: true)

**Response (stream=true):**
```
event: processing_start
data: {"status": "processing", "stage": "started", "request_id": "uuid"}

event: transcription
data: {"transcription": "私は朝は卵豆腐とサラダを食べます。", "detected_language": "ja", "source_language": "ja", "processing_time_ms": 984}

event: translation  
data: {"translation": "I eat egg tofu and salad in the morning.", "source_language": "ja", "target_language": "en", "speaker_gender": "female", "processing_time_ms": 144}

data: <base64_audio_chunk_1>
data: <base64_audio_chunk_2>
... (multiple audio chunks)

event: done
data: {"status": "complete", "total_audio_chunks": 17, "total_audio_bytes": 213992}
```

**Response (stream=false):**
- Returns a complete **WAV file** (audio/wav)
- Includes metadata in headers (X-Transcription, X-Translation, etc.)
- Playable directly with any audio player

### 🆕 POST `/api/v1/chat-audio`

Have a conversation with an LLM-powered agent via audio.

**Pipeline:** Audio → ASR → LLM Response → TTS (same language) → Audio Stream

**Parameters:**
- `audio` (file): Audio file (wav, mp3, m4a, flac, webm, ogg)
- `source_lang` (string): ISO code (e.g., "ja", "en", "hi")
- `speaker_gender` (string): "male" or "female" (default: "female")
- `session_id` (string): Optional session ID for conversation tracking
- `agent_name` (string): Optional agent name for session
- `client_name` (string): Optional client name for session
- `stream` (bool): Enable SSE streaming (default: true)

**Response (stream=true):**
```
event: processing_start
data: {"status": "processing", "stage": "started", "request_id": "uuid"}

event: transcription
data: {"transcription": "I need help with my account", "detected_language": "en", "source_language": "en", "processing_time_ms": 984}

event: llm_response
data: {"llm_response": "I'd be happy to help you with your account. What specific issue are you experiencing?", "language": "en", "speaker_gender": "female", "processing_time_ms": 324}

data: <base64_audio_chunk_1>
data: <base64_audio_chunk_2>
... (multiple audio chunks)

event: done
data: {"status": "complete", "total_audio_chunks": 17, "total_audio_bytes": 213992, "processing_times": {"asr_ms": 984, "llm_ms": 324}}
```

**Response (stream=false):**
- Returns a complete **WAV file** (audio/wav)
- Includes metadata in headers (X-Transcription, X-LLM-Response, etc.)
- Playable directly with any audio player

**Key Differences:**
- No translation - LLM responds in **same language** as input
- Uses conversational AI (Groq LLM) instead of translation model
- Maintains conversation context when using session_id
- Both client and agent messages stored in session

[📖 See detailed chat endpoint documentation](docs/CHAT_ENDPOINT.md)

### GET `/health`

Check service status:
```bash
curl http://localhost:8000/health
```

## 🌍 Language Support

**Supported:** 200+ languages via NLLB-200

**Popular pairs:**
- 🇯🇵 Japanese ↔ 🇺🇸 English
- 🇮🇳 Hindi ↔ 🇺🇸 English
- 🇪🇸 Spanish ↔ 🇫🇷 French
- 🇨🇳 Chinese ↔ 🇰🇷 Korean
- And 200+ more!

## 🧪 Testing

### Progressive SSE Test
```bash
python test_progressive_sse.py audio.wav
```

Shows real-time event timing and user experience improvement.

### Chat Endpoint Test
```bash
python test_chat_endpoint.py audio.wav en
```

Shows conversational AI response with streaming.

### Complete Integration Test
```bash
./test_sse_streaming.sh
```

Tests: health check, SSE events, audio decoding, WAV conversion.

### Memory Leak Test
```bash
./test_memory_leak.sh audio.wav 50
```

Verifies memory stability over multiple requests.

## 📖 Documentation

- **[Chat Endpoint Guide](docs/CHAT_ENDPOINT.md)** - 🆕 LLM conversation endpoint
- **[Chat Testing Guide](docs/TESTING_CHAT_ENDPOINT.md)** - 🆕 How to test chat features
- **[Progressive SSE Client Guide](docs/PROGRESSIVE_SSE_CLIENT.md)** - JavaScript, React, Python examples
- **[Testing Guide](docs/TESTING_GUIDE.md)** - Complete testing procedures
- **[Memory Analysis](docs/MEMORY_LEAK_ANALYSIS.md)** - Memory optimization details
- **[SSE Format Spec](docs/SSE_FORMAT.md)** - Event format documentation
- **[API Design](docs/API_DESIGN_PLAN.md)** - Original design document

## 🎨 Frontend Demo

Modern React frontend with:
- **Progressive updates** - See transcription/translation immediately
- **Stage indicators** - Know what's processing
- **Dark/light mode** - Beautiful UI
- **Audio streaming** - Hear audio as it generates
- **40+ languages** - Easy language selection

```bash
cd frontend-demo
npm install
npm run dev
```

## 💡 Key Improvements

### Performance
- ✅ **5x faster** first feedback (1s vs 5s)
- ✅ **60% less** memory usage
- ✅ **GPU accelerated** inference
- ✅ **Streaming** audio output

### User Experience
- ✅ **Progressive updates** - See results immediately
- ✅ **Real-time progress** - Know current stage
- ✅ **Lower latency** perception
- ✅ **Early validation** - Check transcription quickly

### Technical
- ✅ **Memory optimized** - Fixed major leaks
- ✅ **Resource cleanup** - Proper BytesIO handling
- ✅ **Efficient strings** - O(n) concatenation
- ✅ **WebM support** - Browser recording compatible
- ✅ **LLM Integration** - Groq for conversational AI
- ✅ **Session tracking** - Redis-based conversation memory

## 🔧 Configuration

Edit `config.yaml`:

```yaml
asr:
  model_path: "/path/to/whisper-model"
  device: "cuda"  # or "cpu"
  compute_type: "float16"

translation:
  model_path: "/path/to/nllb-model"
  device: "cuda"
  
tts:
  api_key: "your_cartesia_api_key"
  api_version: "2024-06-10"

groq:
  api_key: "your_groq_api_key"  # For chat endpoint
  model: "llama-3.1-8b-instant"
```

## 🚨 Requirements

- Python 3.8+
- CUDA-enabled GPU (optional, CPU fallback)
- ffmpeg (for audio format support)
- Cartesia API key (for TTS)
- Groq API key (for LLM chat - optional, only needed for chat endpoint)

Install dependencies:
```bash
pip install -r requirements.txt
```

## 📈 Performance Metrics

### Translation Endpoint
Typical 5-second audio file:

| Stage | Time | Memory |
|-------|------|--------|
| Audio Load | 0.1s | 10 MB |
| ASR | 1.0s | 20 MB |
| Translation | 0.2s | 15 MB |
| TTS | 3-4s | 25 MB |
| **Total** | **~5s** | **45 MB peak** |

**Progressive advantage:** User sees results in **1s** instead of **5s**!

### Chat Endpoint (NEW!)
Typical 5-second audio file:

| Stage | Time | Memory |
|-------|------|--------|
| Audio Load | 0.1s | 10 MB |
| ASR | 1.0s | 20 MB |
| LLM Response | 0.3-1.0s | 10 MB |
| TTS | 3-4s | 25 MB |
| **Total** | **~5-6s** | **40 MB peak** |

**Progressive advantage:** User sees transcription + LLM response in **1.3-2s**!

## 🎯 Use Cases

### Translation Endpoint
- **Real-time translation** for conversations
- **Content localization** for videos
- **Accessibility** for hearing-impaired
- **Language learning** tools
- **Cross-language customer support**
- **Meeting translation** services

### Chat Endpoint (NEW!)
- **AI customer service** agents
- **Voice chatbots** for support
- **Interactive IVR** systems
- **Virtual assistants**
- **Conversational AI** applications
- **Voice-enabled help desks**

## 🔒 Production Considerations

- Set `CARTESIA_API_KEY` and `GROQ_API_KEY` as environment variables
- Configure appropriate GPU memory limits
- Set up rate limiting (not included)
- Implement authentication (not included)
- Use reverse proxy (nginx) for production
- Monitor memory usage
- Set up logging aggregation
- Configure session storage (Redis) for chat features

## 🐛 Troubleshooting

### No transcription event
- Check ASR logs
- Verify source language is supported
- Ensure audio file is valid

### No audio chunks
- Check TTS service logs
- Verify Cartesia API key
- Check voice configuration

### High memory usage
- Run memory leak test
- Check logs for GC events
- Verify optimizations are applied

### Frontend not receiving events
- Check CORS configuration
- Verify API URL in frontend
- Check browser console for errors

## 📚 Additional Resources

- [Quick Start Guide](QUICKSTART.md)
- [Progressive SSE Implementation](PROGRESSIVE_SSE_UPDATE_SUMMARY.md)
- [Frontend README](frontend-demo/README.md)
- [API Design Document](docs/API_DESIGN_PLAN.md)

## 🎊 What's New

**Latest Updates (January 2026):**
- ✅ 🆕 **LLM-Powered Chat Endpoint** - Conversational AI with Groq integration
- ✅ 🆕 **Multi-turn Conversation** - Session-based conversation tracking with context
- ✅ 🆕 **Same-language Response** - Agent responds in client's language (no translation)
- ✅ 🆕 **Background Analytics** - Automatic sentiment, summaries, and insights generation
- ✅ Progressive SSE streaming with individual events (processing_start, transcription, translation, done)
- ✅ Fixed SSE streaming bug - now correctly sends progressive events instead of bundled metadata
- ✅ Gender-specific TTS voices (male/female selection)
- ✅ Memory leak fixes (60% reduction in peak memory usage)
- ✅ WebM audio format support for browser recordings
- ✅ Frontend progressive updates with real-time feedback
- ✅ Comprehensive testing tools (test_sse_streaming.sh validates all events)

## 🤝 Contributing

The API is production-ready but can be extended:
- Add more languages to voice_mapper.py
- Implement caching layer
- Add authentication
- Expand test coverage
- Add monitoring dashboards

## 📝 License

[Your License Here]

---

**Built with:** FastAPI • Faster Whisper • NLLB-200 • Cartesia AI • Groq LLM • React

**Status:** ✅ Production Ready

For detailed documentation, see the `docs/` folder.
