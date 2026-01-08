# System Architecture: ASR-Translation-TTS Pipeline

## 🎯 Overview

End-to-end real-time audio translation system with progressive SSE streaming, session management, and LLM-powered conversation insights.

**Domain:** `https://rakuten-d1.shunyalabs.ai/`

---

## 🏗️ High-Level Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              CLIENT LAYER                                    │
├─────────────────────────────────────────────────────────────────────────────┤
│  • React Frontend (rakuten-v1.shunyalabs.ai)                               │
│  • HTTP/HTTPS Clients (cURL, Python, JavaScript)                           │
│  • SSE Event Consumers                                                      │
└──────────────────┬──────────────────────────────────────────────────────────┘
                   │ HTTPS / SSE
                   ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           API GATEWAY LAYER                                  │
├─────────────────────────────────────────────────────────────────────────────┤
│  FastAPI Application (Uvicorn ASGI Server)                                 │
│  ├─ /api/v1/translate-audio (POST) - Main Translation Pipeline             │
│  ├─ /api/v1/sessions/* (GET/POST) - Session Management                     │
│  ├─ /health (GET) - Health Check                                           │
│  └─ /docs (GET) - Swagger UI                                               │
│                                                                              │
│  Middleware:                                                                │
│  • CORS Handler                                                             │
│  • Request ID Generation                                                    │
│  • JSON Structured Logging                                                  │
└──────────────────┬──────────────────────────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         SERVICE MANAGER LAYER                                │
├─────────────────────────────────────────────────────────────────────────────┤
│  Singleton Service Manager (Lifecycle Management)                           │
│  ├─ ASR Service (Neural Speech Recognition)                                │
│  ├─ Translation Service (Neural Machine Translation)                       │
│  ├─ TTS Service (In-house TTS Engine)                                      │
│  ├─ Audio Processor (Audio Processing Library)                             │
│  ├─ Session Manager (Redis Cluster)                                        │
│  ├─ LLM Service (In-house Language Model)                                  │
│  └─ LLM Processor (Background Task)                                         │
└─────┬────────┬────────┬────────┬────────┬────────┬─────────────────────────┘
      │        │        │        │        │        │
      ▼        ▼        ▼        ▼        ▼        ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                        PROCESSING PIPELINE                                   │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  ┌──────────┐   ┌─────────────┐   ┌─────────────┐   ┌──────────┐          │
│  │  Audio   │──▶│     ASR     │──▶│ Translation │──▶│   TTS    │          │
│  │Processor │   │   (Neural)  │   │   (Neural)  │   │ (Neural) │          │
│  └──────────┘   └─────────────┘   └─────────────┘   └──────────┘          │
│       │              │                    │                 │               │
│       │              │                    │                 │               │
│       ▼              ▼                    ▼                 ▼               │
│   Validate       Transcribe          Translate          Synthesize         │
│   Convert        Detect Lang         Map Languages      Stream Audio       │
│   Resample       Extract Segments    Batch Process      Gender Voices      │
│                                                                              │
│  Progressive SSE Events Flow:                                               │
│  processing_start ▶ transcription ▶ translation ▶ audio_chunks ▶ done      │
│                                                                              │
└──────────────────┬──────────────────────────────────────────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                         STORAGE & INFERENCE LAYER                            │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌──────────────────┐  ┌──────────────────┐  ┌──────────────────┐          │
│  │  Redis Cluster   │  │  TTS Engine      │  │  LLM Service     │          │
│  ├──────────────────┤  ├──────────────────┤  ├──────────────────┤          │
│  │ • Sessions       │  │ • TTS Synthesis  │  │ • Summarization  │          │
│  │ • Transcriptions │  │ • Voice Configs  │  │ • Sentiment      │          │
│  │ • LLM Insights   │  │ • SSE Streaming  │  │ • Topic Extract  │          │
│  │ • Analytics      │  │ • 40+ Languages  │  │ • Action Items   │          │
│  └──────────────────┘  └──────────────────┘  └──────────────────┘          │
└─────────────────────────────────────────────────────────────────────────────┘
```

---

## 🔧 Component Architecture

### 1. **API Layer** (FastAPI)

```
api/
├── main.py                    # Application entry, CORS, startup/shutdown
├── endpoints/
│   ├── translate.py          # /api/v1/translate-audio endpoint
│   ├── health.py             # Health check endpoint
│   └── compare.py            # Model comparison endpoint
├── schemas/
│   ├── request.py            # Pydantic request models
│   └── response.py           # Pydantic response models
└── middleware/               # Custom middleware (future)
```

**Key Features:**
- Async request handling (Uvicorn)
- SSE streaming via `StreamingResponse`
- Request ID tracking
- JSON structured logging
- CORS for frontend integration

---

### 2. **Service Layer** (Core Processing)

#### Service Manager Pattern

```python
ServiceManager (Singleton)
├── ASRService              # Neural speech recognition models
├── TranslationService      # Neural machine translation engine
├── TTSService              # In-house text-to-speech engine
├── AudioProcessor          # Audio format conversion
├── SessionManager          # Redis session handler
├── LLMService             # In-house language model service
└── LLMProcessorService    # Background LLM processor
```

**Initialization Flow:**

```
App Startup
    │
    ├─▶ ServiceManager.initialize_all_services()
    │   │
    │   ├─▶ GPU Check (CUDA availability)
    │   │
    │   ├─▶ Load ASR Models (Multi-language Support)
    │   │   └─ Optimized Neural Speech Recognition
    │   │   └─ Batched Inference Pipeline
    │   │
    │   ├─▶ Load Translation Model
    │   │   └─ Neural Machine Translation Engine
    │   │   └─ Inference Optimization Layer
    │   │
    │   ├─▶ Initialize TTS Engine
    │   │   └─ In-house TTS Service
    │   │   └─ Voice Configuration System
    │   │
    │   ├─▶ Create Audio Processor
    │   │   └─ Audio Processing Pipeline
    │   │
    │   ├─▶ Connect Redis Session Manager
    │   │   └─ Secure Redis Connection
    │   │
    │   ├─▶ Initialize LLM Service
    │   │   └─ In-house Language Model
    │   │
    │   └─▶ Start LLM Background Processor
    │       └─ Periodic session processing (15s interval)
    │
    └─▶ Models Pre-loaded & Ready
```

---

### 3. **Processing Pipeline** (Request Flow)

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                        /api/v1/translate-audio                               │
└─────────────────────────────────────────────────────────────────────────────┘
                                   │
                                   ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  STEP 1: REQUEST VALIDATION & PREPROCESSING                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│  ├─ Parse multipart/form-data                                               │
│  ├─ Validate parameters (source_lang, target_lang, speaker_gender)          │
│  ├─ Check audio file format (wav, mp3, m4a, flac, webm, ogg)               │
│  ├─ Validate audio duration (max 300s)                                      │
│  └─ Convert audio to numpy array (16kHz, mono, float32)                     │
│       └─ Pydub (primary) / Librosa (fallback)                               │
└──────────────────────┬──────────────────────────────────────────────────────┘
                       │ [~0.1s]
                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  STEP 2: AUTOMATIC SPEECH RECOGNITION (ASR)                                 │
├─────────────────────────────────────────────────────────────────────────────┤
│  ├─ Select model: Language-specific optimization                            │
│  ├─ Neural speech recognition inference                                     │
│  │   • Device: CUDA GPU (primary) / CPU (fallback)                          │
│  │   • Precision: Quantized neural network                                  │
│  │   • Beam search: Configurable                                            │
│  │   • Speed optimization: Enabled                                          │
│  ├─ Extract segments & full text                                            │
│  ├─ Detect source language                                                  │
│  ├─ Memory cleanup (gc.collect)                                             │
│  └─ 🔥 SSE Event: transcription                                             │
│       {transcription, detected_language, processing_time_ms}                │
└──────────────────────┬──────────────────────────────────────────────────────┘
                       │ [~1.0s]
                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  STEP 3: NEURAL MACHINE TRANSLATION                                         │
├─────────────────────────────────────────────────────────────────────────────┤
│  ├─ Map ISO codes to internal format                                        │
│  │   • Language code normalization                                          │
│  ├─ Neural translation engine                                               │
│  │   • Device: CUDA GPU (primary) / CPU (fallback)                          │
│  │   • Model: Optimized neural translation                                  │
│  │   • Tokenizer: Multi-language tokenization                               │
│  ├─ Extract translated text                                                 │
│  ├─ Memory cleanup                                                           │
│  └─ 🔥 SSE Event: translation                                               │
│       {translation, source_language, target_language, speaker_gender,       │
│        processing_time_ms}                                                  │
└──────────────────────┬──────────────────────────────────────────────────────┘
                       │ [~0.2s]
                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  STEP 4: TEXT-TO-SPEECH SYNTHESIS                                           │
├─────────────────────────────────────────────────────────────────────────────┤
│  ├─ Get voice configuration (gender + language)                             │
│  │   • Language-specific voice selection                                    │
│  │   • Select voice profile from voice library                              │
│  ├─ Prepare TTS synthesis parameters                                        │
│  │   • Neural TTS model selection                                           │
│  │   • voice: Language and gender-specific                                  │
│  │   • output_format: {container: "raw", encoding: "pcm_f32le",            │
│  │                     sample_rate: 24000}                                  │
│  │   • generation_config: {volume, speed, prosody}                          │
│  ├─ Stream synthesis via SSE                                                │
│  │   • Generate audio chunks progressively                                  │
│  │   • Encode audio chunks in base64                                        │
│  │   • 🔥 SSE Event: data (audio chunks, multiple)                         │
│  │       <base64_audio_chunk>                                               │
│  └─ 🔥 SSE Event: done                                                      │
│       {status: "complete", total_audio_chunks, total_audio_bytes,           │
│        processing_times: {asr_ms, translation_ms}}                          │
└──────────────────────┬──────────────────────────────────────────────────────┘
                       │ [~3-4s]
                       ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│  STEP 5: SESSION STORAGE (if session_id provided)                          │
├─────────────────────────────────────────────────────────────────────────────┤
│  ├─ Check if session exists                                                 │
│  ├─ Create session (first request)                                          │
│  │   • session:{session_id} → Redis Hash                                    │
│  │   • Fields: agent_name, client_name, company, language, task,           │
│  │            target_language, created_at, status                           │
│  ├─ Store transcription                                                     │
│  │   • transcriptions:{session_id} → Redis List (LPUSH)                    │
│  │   • Fields: id, speaker, text, translated_text, timestamp,              │
│  │            is_final, confidence, language                                │
│  └─ Increment transcription count                                           │
└──────────────────────┬──────────────────────────────────────────────────────┘
                       │
                       ▼
                  ✅ Complete!
               Total: ~5s for 5s audio
```

---

## 🧠 AI Models & Configuration

### Model Stack

| Component | Model | Framework | Device | Precision | Scale |
|-----------|-------|-----------|--------|-----------|-------|
| **ASR (Multi-language)** | Custom Neural ASR | Optimized Inference | CUDA/CPU | Quantized | Large |
| **ASR (Language-specific)** | Specialized ASR | Optimized Inference | CUDA/CPU | Quantized | Medium |
| **Translation** | Neural MT Engine | Optimized Inference | CUDA/CPU | Quantized | Large |
| **TTS** | Neural TTS System | In-house Engine | CUDA/CPU | Optimized | Proprietary |
| **LLM Insights** | Large Language Model | In-house Service | CUDA/CPU | Optimized | Large |

### Model Configuration (Configured in `config.yaml`)

```yaml
asr:
  model_path: "/models/asr/multilingual"
  language_specific_models: "/models/asr/specialized"
  device: "cuda"
  compute_type: "optimized_quantization"
  beam_size: 3
  optimization: "speed_accuracy_balanced"

translation:
  model_path: "/models/translation/neural_mt"
  device: "cuda"
  compute_type: "quantized"
  batch_optimization: true

tts:
  model_path: "/models/tts/neural_synthesis"
  voice_library: "/models/tts/voices"
  output_format: "pcm_f32le"
  sample_rate: 24000

llm:
  model_path: "/models/llm/language_model"
  inference_optimization: true
  context_window: 8192
```

---

## 💾 Data Storage Architecture

### Redis Data Schema

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              REDIS DATA MODEL                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  1. SESSION METADATA (Redis Hash)                                           │
│     Key: session:{session_id}                                               │
│     Type: HASH                                                               │
│     TTL: None (persistent)                                                   │
│     Fields:                                                                  │
│       • session_id        : UUID                                             │
│       • agent_name        : String                                           │
│       • client_name       : String                                           │
│       • company           : "Rakuten"                                        │
│       • language          : ISO code (agent's language)                      │
│       • target_language   : ISO code (agent hears this)                      │
│       • task              : "transcribe" | "translate"                       │
│       • created_at        : ISO 8601 timestamp                               │
│       • status            : "active" | "completed" | "expired"               │
│       • transcription_count: Integer                                         │
│       • agent_connected   : Boolean                                          │
│       • client_connected  : Boolean                                          │
│                                                                              │
│  2. TRANSCRIPTIONS (Redis List)                                             │
│     Key: transcriptions:{session_id}                                        │
│     Type: LIST (LPUSH - newest first)                                       │
│     TTL: 0 (persistent by default, configurable)                            │
│     Item Structure (JSON):                                                   │
│       {                                                                      │
│         "id": "UUID",                                                        │
│         "session_id": "session_id",                                          │
│         "speaker": "agent" | "client",                                       │
│         "text": "original transcribed text",                                 │
│         "translated_text": "translated text",                                │
│         "is_final": true | false,                                            │
│         "confidence": 0.0-1.0,                                               │
│         "language": "ISO code",                                              │
│         "timestamp": "ISO 8601",                                             │
│         "unix_timestamp": float                                              │
│       }                                                                      │
│                                                                              │
│  3. LLM INSIGHTS (Redis Hash)                                               │
│     Key: llm_insights:{session_id}                                          │
│     Type: HASH                                                               │
│     TTL: None (persistent)                                                   │
│     Fields (JSON values):                                                    │
│       • agent_summary     : LLM-generated summary of agent's speech          │
│       • client_summary    : LLM-generated summary of client's speech         │
│       • sentiment         : Sentiment analysis result                        │
│       • key_topics        : Extracted conversation topics                    │
│       • action_items      : Identified action items                          │
│       • conversation_flow : Conversation structure analysis                  │
│                                                                              │
│  4. ACTIVE SESSIONS (Redis Set)                                             │
│     Key: active_sessions                                                     │
│     Type: SET                                                                │
│     Members: session_id strings                                              │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Storage Flow

```
Translation Request (with session_id)
          │
          ├─▶ Check: session:{session_id} exists?
          │   │
          │   ├─ NO  ──▶ Create session metadata
          │   │          └─ Add to active_sessions set
          │   │
          │   └─ YES ──▶ Continue
          │
          ├─▶ Store transcription
          │   └─ LPUSH transcriptions:{session_id}
          │       └─ Increment transcription_count
          │
          └─▶ Background LLM Processor (every 15s)
              └─ For each active session:
                  ├─ Get transcriptions
                  ├─ Generate insights (In-house LLM)
                  └─ HSET llm_insights:{session_id}
```

---

## 🔄 Background Processing

### LLM Processor Service (Async Task)

```python
# Background Task Started on App Startup
LLMProcessorService.start_processing()
    │
    └─▶ Loop Every 15s:
        │
        ├─▶ Get Active Sessions (from active_sessions set)
        │
        ├─▶ For Each Session:
        │   │
        │   ├─ Get Transcriptions (from transcriptions:{session_id})
        │   │
        │   ├─ Check if enough new content (threshold)
        │   │
        │   ├─ Generate Insights via In-house LLM:
        │   │   ├─ Agent Summary
        │   │   ├─ Client Summary
        │   │   ├─ Sentiment Analysis
        │   │   ├─ Key Topics
        │   │   └─ Action Items
        │   │
        │   └─ Store Insights (HSET llm_insights:{session_id})
        │
        └─▶ Sleep 15s
```

**LLM Prompts:**
- Agent Summary: Concise summary of agent's speech
- Client Summary: Concise summary of client's speech
- Sentiment: Overall conversation sentiment
- Topics: Main topics discussed
- Actions: Identified action items or next steps

---

## 🌐 Language Support Architecture

### Language Mapping Pipeline

```
ISO Code (User Input)
    │
    ├─▶ ASR Layer: ISO → Internal Language Code
    │   • Language code normalization
    │   • Validation: is_language_supported()
    │   • Fallback: Auto-detection
    │
    ├─▶ Translation Layer: ISO → Internal Format
    │   • Language pair mapping
    │   • Script detection and handling
    │   • Mapping: internal language registry
    │
    └─▶ TTS Layer: ISO → Voice Profile
        • Language-specific voice selection
        • Voice profile mapping system
        • Gender Selection: male/female voice profiles
```

### Supported Languages

| Layer | Coverage | Notes |
|-------|----------|-------|
| **ASR** | 99 languages | Includes rare and low-resource languages |
| **Translation** | 200+ languages | All language pairs supported |
| **TTS** | 40+ languages | Native voice synthesis for major languages |

---

## ⚡ Performance & Optimization

### Memory Management

```
Request Lifecycle Memory Optimization:
    │
    ├─▶ Audio Bytes
    │   └─ Delete after conversion to numpy → gc.collect()
    │
    ├─▶ Audio Array (numpy)
    │   └─ Delete after ASR → gc.collect()
    │
    ├─▶ ASR Result (segments)
    │   └─ Extract text only, delete full result → gc.collect()
    │
    ├─▶ Translation Result
    │   └─ Extract translated text, delete result → gc.collect()
    │
    └─▶ TTS Chunks
        └─ Stream directly, no accumulation
```

**Result:** 60% reduction in peak memory usage

### Processing Times (5s audio sample)

| Stage | Time | Optimization |
|-------|------|--------------|
| Audio Load & Validate | 0.1s | Pydub/Librosa fallback |
| ASR (Neural) | 1.0s | Batched pipeline, optimized inference |
| Translation (Neural) | 0.2s | Quantized models, GPU-accelerated |
| TTS (Neural) | 3-4s | Streaming SSE, progressive delivery |
| **Total** | **~5s** | Progressive feedback at 1s (5x faster UX) |

### GPU Utilization

```
CUDA Device: Primary
├─ ASR Service: Quantized neural models
├─ Translation Service: Optimized neural MT
├─ TTS Service: Neural synthesis engine
└─ Fallback: CPU if GPU unavailable

Memory Footprint:
├─ ASR Models: ~2GB VRAM
├─ Translation Model: ~1.5GB VRAM
├─ TTS Model: ~1GB VRAM
└─ Total: ~5GB VRAM (Optimized for enterprise GPUs)
```

---

## 🔐 Security & Configuration

### Environment Variables

```bash
# Required
TTS_SERVICE_KEY=<internal_service_key>
LLM_SERVICE_KEY=<internal_service_key>

# Optional (defaults in config.yaml)
REDIS_URL=<secure_redis_connection>
API_HOST=0.0.0.0
API_PORT=8000
GPU_DEVICE=cuda:0
```

### CORS Configuration

```python
# api/main.py
allow_origins=["*"]  # ⚠️ Configure for production
allow_credentials=True
allow_methods=["*"]
allow_headers=["*"]
```

### Rate Limiting (Configurable)

```yaml
rate_limiting:
  enabled: false  # Enable in production
  requests_per_minute: 60
```

---

## 📊 Monitoring & Observability

### Structured Logging

```json
{
  "timestamp": "2025-01-05T10:30:15.123Z",
  "level": "INFO",
  "event": "request_received",
  "request_id": "uuid-12345",
  "source_lang": "ja",
  "target_lang": "en",
  "speaker_gender": "female",
  "audio_filename": "audio.wav"
}
```

**Log Events:**
- `application_startup` / `application_shutdown`
- `request_received` / `response_complete`
- `asr_processing_start` / `asr_processing_complete`
- `translation_start` / `translation_complete`
- `tts_streaming_start` / `tts_streaming_complete`
- `session_created` / `transcription_stored`
- `llm_insights_generated`

### Health Check Endpoint

```
GET /health
Response:
{
  "status": "healthy",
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

---

## 🚀 Deployment Architecture

### Infrastructure

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         PRODUCTION DEPLOYMENT                                │
├─────────────────────────────────────────────────────────────────────────────┤
│                                                                              │
│  Domain: rakuten-d1.shunyalabs.ai                                           │
│     │                                                                        │
│     ├─▶ HTTPS (SSL/TLS)                                                     │
│     │                                                                        │
│     ├─▶ Reverse Proxy (Nginx/Caddy)                                         │
│     │   ├─ Load Balancing                                                   │
│     │   ├─ SSL Termination                                                  │
│     │   └─ Request Routing                                                  │
│     │                                                                        │
│     └─▶ FastAPI Application                                                 │
│         ├─ Uvicorn Workers: 4                                               │
│         ├─ Host: 0.0.0.0:8000                                               │
│         └─ ASGI Protocol                                                    │
│                                                                              │
│  Backend Services:                                                           │
│  ├─ Redis Cluster - Session Storage                                         │
│  ├─ TTS Engine - Neural Speech Synthesis                                    │
│  └─ LLM Service - Conversation Insights                                     │
│                                                                              │
│  Compute:                                                                    │
│  ├─ GPU: NVIDIA (CUDA-enabled)                                              │
│  ├─ RAM: 16GB+ recommended                                                  │
│  ├─ VRAM: 8GB+ for dual models                                              │
│  └─ Storage: 50GB+ for models                                               │
│                                                                              │
└─────────────────────────────────────────────────────────────────────────────┘
```

### Scaling Considerations

**Horizontal Scaling:**
- Multiple Uvicorn workers (4+)
- Load balancer for request distribution
- Shared Redis for session state

**Vertical Scaling:**
- GPU memory for model size
- RAM for concurrent requests
- CPU cores for Uvicorn workers

**Bottlenecks:**
- TTS synthesis - generation time
- GPU memory - batch size
- Redis - connection pooling

---

## 📁 Project Structure

```
ASR-Translation-TTS/
├── api/                          # API Layer
│   ├── main.py                   # FastAPI app, CORS, startup
│   ├── endpoints/
│   │   ├── translate.py          # Main translation endpoint
│   │   ├── health.py             # Health check
│   │   └── compare.py            # Model comparison
│   ├── schemas/
│   │   ├── request.py            # Request models
│   │   └── response.py           # Response models
│   └── middleware/               # Custom middleware
│
├── services/                     # Service Layer
│   ├── service_manager.py        # Singleton service manager
│   ├── asr_service.py            # Neural speech recognition
│   ├── translation_service.py    # Neural machine translation
│   ├── tts_service.py            # In-house TTS engine
│   ├── audio_processor.py        # Audio conversion
│   ├── session_manager.py        # Redis session handler
│   ├── llm_service.py            # In-house LLM service
│   └── llm_processor.py          # Background LLM processor
│
├── utils/                        # Utilities
│   ├── config.py                 # YAML config loader
│   ├── logger.py                 # Structured logging
│   ├── language_mapper.py        # ISO language mapping
│   └── voice_mapper.py           # Gender voice configs
│
├── models/                       # AI Models (proprietary)
│   ├── asr/                     # Speech recognition models
│   ├── translation/             # Neural MT models
│   ├── tts/                     # Text-to-speech models
│   └── llm/                     # Language models
│
├── docs/                         # Documentation
│   ├── API_TRANSLATE_AUDIO_DOCUMENTATION.md
│   ├── SYSTEM_ARCHITECTURE.md   # This file
│   ├── PROGRESSIVE_SSE_CLIENT.md
│   └── TESTING_GUIDE.md
│
├── frontend-demo/               # React frontend
│   └── src/App.jsx              # SSE client example
│
├── tests/                       # Test scripts
│   ├── test_progressive_sse.py
│   └── test_sse_streaming.sh
│
├── config.yaml                  # Main configuration
├── main.py                      # Entry point
├── requirements.txt             # Python dependencies
└── README.md                    # Project README
```

---

## 🔄 Request Flow Diagram

```
Client Request
    │
    │ POST /api/v1/translate-audio
    │ Content-Type: multipart/form-data
    │ {audio, source_lang, target_lang, speaker_gender, session_id}
    │
    ▼
┌────────────────────────────────────────────────────────────────────┐
│ FastAPI Endpoint Handler                                           │
│ ├─ Generate request_id                                             │
│ ├─ Log: request_received                                           │
│ └─ Call: stream_tts_synthesis() or process_non_streaming()        │
└────────┬───────────────────────────────────────────────────────────┘
         │
         ▼
┌────────────────────────────────────────────────────────────────────┐
│ Audio Preprocessing                                                │
│ ├─ AudioProcessor.validate_audio()                                 │
│ └─ AudioProcessor.file_to_numpy() → 16kHz mono float32            │
└────────┬───────────────────────────────────────────────────────────┘
         │
         ├─ SSE: processing_start
         │
         ▼
┌────────────────────────────────────────────────────────────────────┐
│ ASR Processing                                                     │
│ ├─ Select model (Hindi if hi, else Default)                       │
│ ├─ ASRService.transcribe(audio_array)                             │
│ └─ Extract: text, language, segments                              │
└────────┬───────────────────────────────────────────────────────────┘
         │
         ├─ SSE: transcription {text, language, time_ms}
         │
         ▼
┌────────────────────────────────────────────────────────────────────┐
│ Translation Processing                                             │
│ ├─ Map: ISO → Internal format                                      │
│ ├─ TranslationService.translate(text, src, tgt)                   │
│ └─ Extract: translated_text                                       │
└────────┬───────────────────────────────────────────────────────────┘
         │
         ├─ SSE: translation {translation, languages, gender, time_ms}
         │
         ▼
┌────────────────────────────────────────────────────────────────────┐
│ TTS Streaming                                                      │
│ ├─ Get voice_config (language + gender)                           │
│ ├─ TTSService.synthesize_stream() → Neural TTS Engine             │
│ └─ Yield: base64-encoded audio chunks                             │
└────────┬───────────────────────────────────────────────────────────┘
         │
         ├─ SSE: data <base64_chunk_1>
         ├─ SSE: data <base64_chunk_2>
         ├─ ... (multiple chunks)
         ├─ SSE: data <base64_chunk_N>
         │
         ├─ SSE: done {status, chunks, bytes, times}
         │
         ▼
┌────────────────────────────────────────────────────────────────────┐
│ Session Storage (if session_id)                                   │
│ ├─ SessionManager.create_session() (first time)                   │
│ ├─ SessionManager.add_transcription()                             │
│ └─ Redis: HSET session, LPUSH transcriptions                      │
└────────┬───────────────────────────────────────────────────────────┘
         │
         ▼
    Client Receives:
    ├─ Transcription at ~1s
    ├─ Translation at ~1.2s
    ├─ Audio chunks at ~1.2-5s
    └─ Done event at ~5s
```

---

## 🧪 Testing Strategy

### Unit Tests
- Service initialization
- Language mapping
- Audio conversion
- Voice configuration

### Integration Tests
- End-to-end pipeline
- SSE streaming validation
- Session management
- Redis storage

### Load Tests
- Concurrent requests
- Memory leak detection
- GPU utilization
- Response times

### Test Scripts
```bash
# Progressive SSE test
python test_progressive_sse.py audio.wav

# Complete integration test
./test_sse_streaming.sh

# Memory stability test
./test_memory_leak.sh audio.wav 50
```

---

## 🎯 Key Design Decisions

### 1. **Singleton Pattern for Services**
- **Why:** Prevent multiple model loads (expensive)
- **Trade-off:** Global state, but models are stateless

### 2. **Progressive SSE Streaming**
- **Why:** 5x faster user feedback (1s vs 5s)
- **Trade-off:** More complex client handling

### 3. **Optimized Model Inference**
- **Why:** 4-8x faster inference, lower memory footprint
- **Trade-off:** Requires model optimization process

### 4. **Redis for Sessions**
- **Why:** Fast, persistent, distributed-ready
- **Trade-off:** Requires Redis infrastructure

### 5. **Background LLM Processing**
- **Why:** Non-blocking, batch insights generation
- **Trade-off:** Delayed insights (15s interval)

### 6. **Neural TTS Engine**
- **Why:** High-quality voice synthesis, streaming capability
- **Trade-off:** Computational requirements for real-time synthesis

---

## 📈 Future Enhancements

### Performance
- [ ] Model quantization to INT4
- [ ] Batch request processing
- [ ] Caching for repeated translations
- [ ] WebSocket for bidirectional communication

### Features
- [ ] Real-time streaming ASR (chunk-based)
- [ ] Speaker diarization
- [ ] Custom voice cloning
- [ ] Multi-speaker translation

### Infrastructure
- [ ] Kubernetes deployment
- [ ] Horizontal pod autoscaling
- [ ] Distributed tracing (OpenTelemetry)
- [ ] Metrics dashboard (Grafana)

### Security
- [ ] API key authentication
- [ ] Rate limiting per user
- [ ] Input sanitization
- [ ] Audit logging

---

## 📚 Key Technologies

| Category | Technology | Purpose |
|----------|-----------|---------|
| **Web Framework** | FastAPI | Async API, SSE streaming |
| **ASGI Server** | Uvicorn | Production server |
| **ASR** | Neural Speech Recognition | Speech-to-text conversion |
| **Translation** | Neural MT Engine | Machine translation |
| **TTS** | In-house Neural TTS | Speech synthesis |
| **LLM** | Large Language Model | Conversation insights |
| **Session Store** | Redis Cluster | Persistent sessions |
| **Audio Processing** | Audio Libraries | Format conversion |
| **GPU Acceleration** | CUDA + Deep Learning Frameworks | Model inference |
| **Configuration** | YAML | Centralized config |
| **Logging** | Structured Logging (JSON) | System observability |

---

## 🏁 Summary

### System Capabilities
✅ Real-time audio translation (40+ languages)  
✅ Progressive SSE streaming (5x faster UX)  
✅ Gender-specific TTS voices  
✅ Session management with Redis  
✅ LLM-powered conversation insights  
✅ Memory-optimized pipeline (60% reduction)  
✅ GPU-accelerated inference  
✅ Production-ready deployment  

### Performance Profile
- **Latency:** ~1s for transcription, ~5s total
- **Throughput:** Limited by GPU capacity and model inference
- **Memory:** ~4GB VRAM, ~8GB RAM
- **Scalability:** Horizontal with load balancer

### Production Status
🟢 **Deployed:** https://rakuten-d1.shunyalabs.ai/  
🟢 **API Docs:** https://rakuten-d1.shunyalabs.ai/docs  
🟢 **Frontend:** https://rakuten-v1.shunyalabs.ai/  

---

**Document Version:** 1.0.0  
**Last Updated:** January 2026  
**System Status:** ✅ Production Ready  
**Confidential:** Client Architecture Document

