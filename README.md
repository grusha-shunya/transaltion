# Audio Translation API

**End-to-end audio translation service with real-time streaming**

Transform audio from one language to another with a complete pipeline: **Audio Input → ASR (Speech-to-Text) → Translation → TTS (Text-to-Speech) → Audio Stream Output**

---

## Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [Quick Start](#quick-start)
- [Installation](#installation)
- [Configuration](#configuration)
- [Usage](#usage)
- [API Documentation](#api-documentation)
- [Language Support](#language-support)
- [Project Structure](#project-structure)
- [Development](#development)
- [Troubleshooting](#troubleshooting)
- [Documentation](#documentation)
- [License](#license)

---

## Overview

The Audio Translation API provides a production-ready solution for translating audio content between 200+ languages with real-time streaming capabilities. The system processes audio through three AI-powered stages:

1. **ASR (Automatic Speech Recognition)** - Transcribes audio using faster-whisper (optimized Whisper model)
2. **Translation** - Translates text using Meta's NLLB-200 (No Language Left Behind) model
3. **TTS (Text-to-Speech)** - Converts translated text to natural speech using Cartesia AI

### Key Benefits

- **Real-time Streaming**: SSE (Server-Sent Events) streaming for immediate audio playback
- **Multi-language Support**: 200+ languages via NLLB-200 model
- **Voice Customization**: Male/female voice selection per language
- **Production Ready**: Comprehensive logging, error handling, and health monitoring
- **GPU Accelerated**: Optimized for CUDA-enabled GPUs with fallback to CPU
- **Flexible Integration**: REST API with detailed metadata in response headers

---

## Features

### Core Capabilities

✅ **Audio Translation Pipeline**
- Multi-format audio input support (WAV, MP3, M4A, FLAC, WebM, OGG)
- Real-time SSE streaming or complete audio file response
- Processing metadata in response headers (transcription, translation, timing)

✅ **Language Processing**
- 200+ language pairs via NLLB-200
- Automatic language detection with Whisper
- ISO 639-1/639-3 language code support

✅ **Voice Synthesis**
- Cartesia AI powered text-to-speech
- Gender-specific voices (male/female) per language
- High-quality 24kHz audio output (PCM f32le format)

✅ **Production Features**
- Structured JSON logging with request tracing
- Health check endpoint with service status
- GPU/CPU automatic detection and configuration
- CORS enabled for web integration
- Audio validation and preprocessing

---

## Architecture

### System Components

```
┌─────────────────┐
│  Audio Input    │ (WAV, MP3, M4A, FLAC, WebM, OGG)
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ Audio Processor │ → Validation, Format Conversion
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  ASR Service    │ → faster-whisper (Whisper model)
│                 │   Transcribes audio to text
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   Translation   │ → NLLB-200 (CTranslate2)
│     Service     │   Translates text between languages
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   TTS Service   │ → Cartesia AI API
│                 │   Converts text to speech
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│  SSE Streaming  │ → Server-Sent Events
│                 │   Base64-encoded audio chunks
└─────────────────┘
```

### Technology Stack

- **Web Framework**: FastAPI (async Python web framework)
- **ASR**: faster-whisper (optimized Whisper implementation)
- **Translation**: NLLB-200 via CTranslate2 (Meta's translation model)
- **TTS**: Cartesia AI API (neural voice synthesis)
- **Audio Processing**: librosa, pydub, soundfile
- **Inference**: CTranslate2 (optimized inference engine)
- **ML Framework**: PyTorch (GPU acceleration)

---

## Quick Start

### Prerequisites

- Python 3.8 or higher
- CUDA-capable GPU (recommended, CPU mode supported)
- Cartesia API key ([sign up here](https://cartesia.ai))
- 10GB+ disk space for models

### Installation

1. **Clone the repository**
```bash
git clone <repository-url>
cd translation-poc
```

2. **Install dependencies**
```bash
pip install -r requirements.txt
```

3. **Configure the API**

Copy the example configuration:
```bash
cp config.example.yaml config.yaml
```

Edit `config.yaml` and set:
- `asr.model_path`: Path to your Whisper model (CTranslate2 format)
- `translation.model_path`: Path to your NLLB model (CTranslate2 format)
- `tts.api_key`: Your Cartesia API key

4. **Start the server**
```bash
python main.py
```

The API will be available at `http://localhost:8000`

### Quick Test

```bash
# Health check
curl http://localhost:8000/health

# Translate audio
curl -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@your_audio.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "speaker_gender=female" \
  -F "stream=true" \
  --output output.sse

# Decode SSE to PCM audio
python sse_client_decoder.py --file output.sse --output output.pcm

# Convert to WAV and play
ffmpeg -f f32le -ar 24000 -ac 1 -i output.pcm output.wav
ffplay output.wav
```

---

## Installation

### System Requirements

**Hardware:**
- CPU: Multi-core processor (4+ cores recommended)
- RAM: 8GB minimum, 16GB+ recommended
- GPU: NVIDIA GPU with 8GB+ VRAM (optional but recommended)
- Storage: 10GB+ for models

**Software:**
- Python 3.8, 3.9, 3.10, or 3.11
- CUDA 11.x or 12.x (if using GPU)
- ffmpeg (for audio format support)

### Step-by-Step Installation

#### 1. Install System Dependencies

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install -y python3 python3-pip ffmpeg
```

**macOS:**
```bash
brew install python ffmpeg
```

**Windows:**
- Install Python from [python.org](https://www.python.org/)
- Install ffmpeg from [ffmpeg.org](https://ffmpeg.org/)

#### 2. Set Up Python Environment

```bash
# Create virtual environment (recommended)
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Upgrade pip
pip install --upgrade pip
```

#### 3. Install Python Dependencies

```bash
pip install -r requirements.txt
```

**Dependencies include:**
- `fastapi` - Web framework
- `uvicorn` - ASGI server
- `faster-whisper` - Optimized Whisper ASR
- `ctranslate2` - Optimized inference engine
- `transformers` - HuggingFace tokenizers
- `torch` - PyTorch ML framework
- `librosa`, `soundfile`, `pydub` - Audio processing
- `httpx` - HTTP client for Cartesia API
- `pyyaml` - Configuration management

#### 4. Download Models

**Option A: Download Pre-converted Models**

If you have pre-converted CTranslate2 models:
```bash
# Place models in your desired location
mkdir -p models
# Copy your models to:
# - models/whisper-ct2/
# - models/nllb-200-ct2/
```

**Option B: Convert Models from HuggingFace**

For Whisper (ASR):
```bash
ct2-transformers-converter --model openai/whisper-large-v3 \
  --output_dir models/whisper-ct2 \
  --copy_files tokenizer.json \
  --quantization float16
```

For NLLB-200 (Translation):
```bash
ct2-transformers-converter --model facebook/nllb-200-distilled-600M \
  --output_dir models/nllb-200-ct2 \
  --quantization int8
```

#### 5. Configure API Key

Set your Cartesia API key as an environment variable:
```bash
export CARTESIA_API_KEY="your_api_key_here"
```

Or add it directly in `config.yaml`:
```yaml
tts:
  api_key: "your_api_key_here"
```

---

## Configuration

### Configuration File: `config.yaml`

The API is configured via `config.yaml`. See `config.example.yaml` for all options.

#### Key Configuration Sections

**API Settings:**
```yaml
api:
  host: "0.0.0.0"
  port: 8000
  workers: 4
  max_request_size: 52428800  # 50MB
```

**ASR (Whisper) Settings:**
```yaml
asr:
  model_path: "/path/to/whisper-ct2-model"
  device: "cuda"  # or "cpu"
  compute_type: "float16"  # or "int8", "float32"
  beam_size: 5
```

**Translation (NLLB) Settings:**
```yaml
translation:
  model_path: "/path/to/nllb-ct2-model"
  tokenizer_name: "facebook/nllb-200-distilled-600M"
  device: "cuda"
  compute_type: "int8"
```

**TTS (Cartesia) Settings:**
```yaml
tts:
  api_key: "your_api_key"
  api_version: "2025-04-16"
  api_base_url: "https://api.cartesia.ai"
  default_output_format:
    container: "raw"
    encoding: "pcm_f32le"
    sample_rate: 24000
```

**Audio Processing:**
```yaml
audio:
  max_duration: 300  # seconds
  supported_formats: ["wav", "mp3", "m4a", "flac", "ogg"]
  target_sample_rate: 16000
```

**Logging:**
```yaml
logging:
  level: "INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL
```

### Environment Variables

- `CARTESIA_API_KEY` - Cartesia API key (required)
- `LOG_LEVEL` - Logging level (optional, default: INFO)

---

## Usage

### Starting the Server

**Using main.py:**
```bash
python main.py
```

**Using uvicorn directly:**
```bash
uvicorn api.main:app --host 0.0.0.0 --port 8000 --workers 4
```

**With custom configuration:**
```bash
python main.py --config custom_config.yaml
```

### API Endpoints

#### 1. Health Check

```bash
GET /health
```

**Response:**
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

#### 2. Translate Audio (Streaming Mode)

```bash
POST /api/v1/translate-audio
```

**Request Parameters:**
- `audio` (file, required): Audio file to translate
- `source_lang` (string, required): Source language ISO code (e.g., "ja", "en", "hi")
- `target_lang` (string, required): Target language ISO code (e.g., "ja", "en", "hi")
- `speaker_gender` (string, optional): Voice gender - "male" or "female" (default: "female")
- `stream` (boolean, optional): Enable streaming (default: true)

**Response (Streaming):**
- Content-Type: `text/event-stream`
- Body: SSE formatted stream with base64-encoded audio chunks

**Response Headers:**
- `X-Transcription`: Base64-encoded original transcription
- `X-Translation`: Base64-encoded translated text
- `X-Source-Language`: Source language ISO code
- `X-Target-Language`: Target language ISO code
- `X-Speaker-Gender`: Selected voice gender
- `X-Processing-Time`: Total processing time in milliseconds
- `X-Transcription-Encoding`: "base64"
- `X-Translation-Encoding`: "base64"

**Example (cURL):**
```bash
curl -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@japanese_audio.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "speaker_gender=female" \
  -F "stream=true" \
  --output output.sse
```

**Example (Python):**
```python
import httpx
import base64

async def translate_audio():
    url = "http://localhost:8000/api/v1/translate-audio"
    
    files = {"audio": open("input.wav", "rb")}
    data = {
        "source_lang": "ja",
        "target_lang": "en",
        "speaker_gender": "female",
        "stream": True
    }
    
    async with httpx.AsyncClient() as client:
        async with client.stream("POST", url, files=files, data=data) as response:
            # Get metadata from headers
            transcription = base64.b64decode(
                response.headers.get("X-Transcription")
            ).decode('utf-8')
            translation = base64.b64decode(
                response.headers.get("X-Translation")
            ).decode('utf-8')
            
            print(f"Transcription: {transcription}")
            print(f"Translation: {translation}")
            
            # Decode SSE audio stream
            audio_chunks = []
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data_content = line[6:]
                    if not data_content.startswith("{"):
                        audio_chunk = base64.b64decode(data_content)
                        audio_chunks.append(audio_chunk)
            
            # Save audio
            with open("output.pcm", "wb") as f:
                f.write(b''.join(audio_chunks))
```

#### 3. Translate Audio (Non-streaming Mode)

**Request:**
```bash
curl -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@input.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "speaker_gender=male" \
  -F "stream=false" \
  --output output.pcm
```

**Response:**
- Content-Type: `audio/pcm`
- Body: Raw PCM audio (32-bit float, 24kHz, mono)

### Decoding SSE Audio

Use the provided decoder script:

```bash
# Decode SSE file to PCM
python sse_client_decoder.py --file output.sse --output audio.pcm

# Or pipe directly from curl
curl -N -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@input.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  | python sse_client_decoder.py --stdin --output audio.pcm
```

### Playing Audio

**Using ffplay (direct playback):**
```bash
ffplay -f f32le -ar 24000 -ac 1 output.pcm
```

**Convert to WAV (for standard players):**
```bash
ffmpeg -f f32le -ar 24000 -ac 1 -i output.pcm output.wav
vlc output.wav
```

### Audio Format Details

- **Format**: PCM (raw audio)
- **Encoding**: 32-bit float little-endian (`pcm_f32le`)
- **Sample Rate**: 24,000 Hz
- **Channels**: 1 (mono)
- **Byte Order**: Little-endian

---

## API Documentation

### Interactive API Documentation

Once the server is running, visit:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### SSE Response Format

The streaming endpoint returns Server-Sent Events (SSE) in the following format:

```
event: metadata
data: {"transcription":"...","translation":"...","source_language":"ja","target_language":"en","speaker_gender":"female","processing_time":{"asr_ms":1234,"translation_ms":567}}

data: <base64_encoded_audio_chunk>

data: <base64_encoded_audio_chunk>

data: <base64_encoded_audio_chunk>

event: done
data: {"status":"complete","total_audio_chunks":150,"total_audio_bytes":614400}
```

**Event Types:**
1. `metadata` - Contains transcription, translation, and processing metadata
2. `data` - Base64-encoded audio chunk (no event name, just "data:")
3. `done` - Stream completion with summary statistics

---

## Language Support

The API supports 200+ languages through NLLB-200 and Whisper models.

### Commonly Used Languages

| Language | ISO Code | Whisper | NLLB | Cartesia TTS |
|----------|----------|---------|------|--------------|
| English | en | ✅ | ✅ | ✅ |
| Japanese | ja | ✅ | ✅ | ✅ |
| Hindi | hi | ✅ | ✅ | ✅ |
| Spanish | es | ✅ | ✅ | ✅ |
| French | fr | ✅ | ✅ | ✅ |
| German | de | ✅ | ✅ | ✅ |
| Chinese | zh | ✅ | ✅ | ✅ |
| Korean | ko | ✅ | ✅ | ✅ |
| Portuguese | pt | ✅ | ✅ | ✅ |
| Russian | ru | ✅ | ✅ | ✅ |
| Arabic | ar | ✅ | ✅ | ✅ |
| Italian | it | ✅ | ✅ | ✅ |
| Turkish | tr | ✅ | ✅ | ✅ |
| Bengali | bn | ✅ | ✅ | ✅ |
| Vietnamese | vi | ✅ | ✅ | ✅ |

### Full Language List

See `utils/language_mapper.py` for the complete list of 200+ supported languages.

### Language Code Mappings

The system handles three language code formats:

1. **ISO 639-1/639-3** (API input): `ja`, `en`, `hi`, etc.
2. **NLLB lang_script** (internal translation): `jpn_Jpan`, `eng_Latn`, `hin_Deva`
3. **Cartesia codes** (TTS): `ja`, `en`, `hi`

Language codes are automatically mapped internally.

### Checking Language Support

```python
from utils.language_mapper import iso_to_nllb, iso_to_cartesia

# Check if language is supported
try:
    nllb_code = iso_to_nllb("ja")  # Returns "jpn_Jpan"
    cartesia_code = iso_to_cartesia("ja")  # Returns "ja"
    print(f"Language 'ja' is supported")
except ValueError as e:
    print(f"Language not supported: {e}")
```

---

## Project Structure

```
translation-poc/
├── api/                          # FastAPI application
│   ├── main.py                   # App initialization, CORS, startup/shutdown
│   ├── endpoints/                # API endpoints
│   │   ├── translate.py          # Main translation endpoint
│   │   └── health.py             # Health check endpoint
│   ├── schemas/                  # Pydantic models
│   │   ├── request.py            # Request validation models
│   │   └── response.py           # Response models
│   └── middleware/               # Custom middleware
│
├── services/                     # Core business logic
│   ├── asr_service.py            # ASR service (faster-whisper)
│   ├── translation_service.py   # Translation service (NLLB)
│   ├── tts_service.py            # TTS service (Cartesia API)
│   ├── audio_processor.py       # Audio validation & conversion
│   └── service_manager.py       # Service lifecycle management
│
├── utils/                        # Utility modules
│   ├── language_mapper.py       # ISO ↔ NLLB ↔ Cartesia mappings
│   ├── voice_mapper.py          # Cartesia voice ID mappings
│   ├── config.py                # Configuration loader
│   └── logger.py                # Structured logging setup
│
├── poc_files/                    # Proof-of-concept and helper scripts
│   └── inference_nllb.py        # NLLB translation implementation
│
├── tests/                        # Test suite
│   └── fixtures/                # Test fixtures
│
├── docs/                         # Documentation
│   ├── README_CLIENT.md         # API integration guide
│   ├── README_TESTING.md        # Testing guide
│   ├── SSE_FORMAT.md            # SSE protocol details
│   └── QUICKSTART.md            # Quick start guide
│
├── main.py                       # Application entry point
├── config.yaml                   # Configuration file
├── config.example.yaml          # Example configuration
├── requirements.txt             # Python dependencies
├── .gitignore                   # Git ignore rules
│
├── sse_client_decoder.py        # SSE audio decoder utility
├── test_sse_streaming.sh        # Integration test script
├── test_cartesia_tts.py         # Cartesia TTS test script
└── README.md                     # This file
```

### Key Files Description

**API Layer:**
- `api/main.py` - FastAPI app initialization, middleware, startup/shutdown events
- `api/endpoints/translate.py` - Main translation endpoint with streaming logic
- `api/endpoints/health.py` - Health check and service status endpoint

**Service Layer:**
- `services/asr_service.py` - Whisper-based speech recognition (singleton pattern)
- `services/translation_service.py` - NLLB-200 translation (singleton pattern)
- `services/tts_service.py` - Cartesia TTS API integration
- `services/service_manager.py` - Centralized service initialization and management

**Utilities:**
- `utils/language_mapper.py` - Language code conversion (200+ languages)
- `utils/voice_mapper.py` - Voice selection by language and gender
- `utils/config.py` - YAML configuration management
- `utils/logger.py` - Structured JSON logging

**Client Tools:**
- `sse_client_decoder.py` - Decode SSE streams to PCM audio
- `test_sse_streaming.sh` - End-to-end testing script
- `test_cartesia_tts.py` - Cartesia API testing utility

---

## Development

### Running in Development Mode

```bash
# Install development dependencies
pip install -r requirements.txt

# Run with auto-reload
uvicorn api.main:app --reload --host 0.0.0.0 --port 8000

# Run with debug logging
LOG_LEVEL=DEBUG python main.py
```

### Code Style

This project follows PEP 8 style guidelines. Key conventions:

- **Indentation**: 4 spaces
- **Line length**: 100 characters maximum
- **Docstrings**: Google style docstrings
- **Type hints**: Use type hints for function signatures

### Logging

The API uses structured JSON logging for production monitoring:

```python
logger.info("request_received", extra={
    "request_id": request_id,
    "source_lang": source_lang,
    "target_lang": target_lang,
    "audio_size_bytes": len(audio_bytes)
})
```

Log levels:
- `DEBUG` - Detailed diagnostic information
- `INFO` - General informational messages
- `WARNING` - Warning messages (non-critical issues)
- `ERROR` - Error messages (critical issues)

### Testing

Run the integration test script:

```bash
./test_sse_streaming.sh
```

Run Cartesia TTS tests:

```bash
python test_cartesia_tts.py
```

For detailed testing instructions, see [docs/README_TESTING.md](docs/README_TESTING.md).

### Adding New Languages

1. **Check NLLB support**: Verify the language is in `utils/language_mapper.py`
2. **Add Cartesia voice**: Add voice ID in `utils/voice_mapper.py`
3. **Test**: Use test scripts to validate the language pair

### Performance Optimization

**GPU Memory Optimization:**
```yaml
# Use lower compute types
asr:
  compute_type: "int8"  # Instead of float16
translation:
  compute_type: "int8"
```

**CPU Mode:**
```yaml
asr:
  device: "cpu"
  compute_type: "int8"
translation:
  device: "cpu"
  compute_type: "int8"
```

**Batch Processing:**
For multiple translations, consider batching at the application level.

---

## Troubleshooting

### Common Issues and Solutions

#### 1. Model Not Found

**Error:** `FileNotFoundError: Model not found at path`

**Solution:**
- Verify model paths in `config.yaml`
- Ensure models are downloaded and in CTranslate2 format
- Check file permissions

```bash
ls -la /path/to/model
```

#### 2. Cartesia API Errors

**Error:** `Cartesia API error: 401 Unauthorized`

**Solution:**
- Verify `CARTESIA_API_KEY` is set correctly
- Check API key is active on Cartesia dashboard
- Ensure API version matches Cartesia's current version

```bash
echo $CARTESIA_API_KEY
# Should output your API key
```

#### 3. GPU Out of Memory

**Error:** `RuntimeError: CUDA out of memory`

**Solution:**
- Reduce `compute_type` to int8
- Use CPU mode instead
- Process shorter audio segments
- Close other GPU applications

```yaml
asr:
  device: "cpu"  # Or reduce compute_type
  compute_type: "int8"
```

#### 4. Audio Format Not Supported

**Error:** `Invalid audio file: Could not decode audio`

**Solution:**
- Install ffmpeg: `sudo apt install ffmpeg`
- Verify audio file is not corrupted
- Convert to WAV format first

```bash
ffmpeg -i input.mp3 output.wav
```

#### 5. Language Not Supported

**Error:** `Unsupported ISO language code: xx`

**Solution:**
- Check supported languages in `utils/language_mapper.py`
- Use ISO 639-1 or 639-3 codes
- Some TTS languages may fall back to English

#### 6. SSE Stream Contains Binary Data

**Error:** Binary garbage in terminal instead of SSE format

**Solution:**
- This is expected for old API versions
- Ensure you're using the latest version with SSE support
- Use `--output file.sse` with curl to save stream

```bash
curl -N ... --output output.sse
```

#### 7. Empty Audio Output

**Error:** Audio file created but has no sound

**Solution:**
- Check API logs for TTS errors
- Verify Cartesia API quota not exceeded
- Ensure translation produced valid text
- Check audio format parameters

```bash
# Verify PCM format
ffplay -f f32le -ar 24000 -ac 1 output.pcm
```

#### 8. Slow Processing

**Issue:** Translation takes too long

**Solution:**
- Use GPU acceleration (`device: "cuda"`)
- Reduce beam size: `beam_size: 1`
- Use int8 quantization
- Check network latency to Cartesia API
- Monitor CPU/GPU utilization

```bash
# Monitor GPU
nvidia-smi -l 1

# Monitor CPU
htop
```

### Debugging Tips

**Enable debug logging:**
```bash
LOG_LEVEL=DEBUG python main.py
```

**Check service health:**
```bash
curl http://localhost:8000/health | python -m json.tool
```

**Test individual services:**
```bash
# Test ASR
python -c "from services.asr_service import ASRService; asr = ASRService(); print('ASR OK')"

# Test Translation
python -c "from services.translation_service import TranslationService; t = TranslationService(); print('Translation OK')"
```

**Monitor API logs:**
```bash
tail -f logs/api.log
```

---

## Documentation

For detailed documentation, see:

- **[API Integration Guide](docs/README_CLIENT.md)** - Complete guide for integrating with the API
- **[Testing Guide](docs/README_TESTING.md)** - Comprehensive testing instructions
- **[SSE Format Specification](docs/SSE_FORMAT.md)** - SSE protocol details
- **[Quick Start Guide](docs/QUICKSTART.md)** - Get started in 5 minutes

### Additional Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [faster-whisper GitHub](https://github.com/guillaumekln/faster-whisper)
- [NLLB-200 Model Card](https://huggingface.co/facebook/nllb-200-distilled-600M)
- [Cartesia AI API Docs](https://docs.cartesia.ai/)
- [CTranslate2 Documentation](https://opennmt.net/CTranslate2/)

---

## Contributing

Contributions are welcome! Please follow these guidelines:

1. Fork the repository
2. Create a feature branch: `git checkout -b feature/your-feature`
3. Commit your changes: `git commit -am 'Add new feature'`
4. Push to the branch: `git push origin feature/your-feature`
5. Submit a pull request

### Development Guidelines

- Write clear commit messages
- Add tests for new features
- Update documentation
- Follow PEP 8 style guide
- Add type hints to functions

---

## License

[Add your license here - e.g., MIT, Apache 2.0, etc.]

---

## Acknowledgments

- **OpenAI Whisper** - Speech recognition model
- **Meta NLLB** - Neural machine translation
- **Cartesia AI** - High-quality text-to-speech
- **CTranslate2** - Optimized inference engine
- **FastAPI** - Modern web framework

---

## Support

For issues, questions, or contributions:

- **Issues**: [GitHub Issues](https://github.com/your-repo/issues)
- **Discussions**: [GitHub Discussions](https://github.com/your-repo/discussions)
- **Email**: your-email@example.com

---

## Changelog

### Version 1.0.0 (Current)

- ✅ Complete audio translation pipeline (ASR → Translation → TTS)
- ✅ SSE streaming support
- ✅ 200+ language support via NLLB-200
- ✅ Gender-specific voice selection
- ✅ Production-ready logging and monitoring
- ✅ GPU/CPU support
- ✅ Health check endpoint
- ✅ Comprehensive documentation

---

**Built with ❤️ for the open-source community**
