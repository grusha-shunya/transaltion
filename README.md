# Rakuten Multilingual ASR + Translation + TTS Pipeline

End-to-end pipeline for multilingual speech recognition, translation, and text-to-speech. Built with FastAPI, supporting 18 languages for ASR and 17 languages for translation.

## Architecture

```
Audio Input → [Qwen3-ASR] → Text → [NLLB v4] → Translated Text → [Cartesia TTS] → Audio Output
                18 langs              17 langs                        40+ langs
```

| Component | Model | Languages |
|-----------|-------|-----------|
| **ASR** | [Qwen3-ASR-1.7B (finetuned)](https://huggingface.co/Grushashunyalabsai/qwen3-asr-rakuten-multilingual-18lang) | 18 |
| **Translation** | [NLLB v4 CT2 INT8](https://huggingface.co/Grushashunyalabsai/nllb-v4-multilang-ct2-int8) | 17 |
| **TTS** | Cartesia API | 40+ |

## Supported Languages

| Language | ASR | Translation | ISO | NLLB Code |
|----------|-----|-------------|-----|-----------|
| English | Yes | Yes | en | eng_Latn |
| Chinese (Simplified) | Yes | Yes | zh | zho_Hans |
| French | Yes | Yes | fr | fra_Latn |
| Portuguese | Yes | Yes | pt | por_Latn |
| Korean | Yes | Yes | ko | kor_Hang |
| Vietnamese | Yes | Yes | vi | vie_Latn |
| Hindi | Yes | Yes | hi | hin_Deva |
| Thai | Yes | Yes | th | tha_Thai |
| Indonesian | Yes | Yes | id | ind_Latn |
| Tamil | Yes | Yes | ta | tam_Taml |
| Urdu | Yes | Yes | ur | urd_Arab |
| Nepali | Yes | Yes | ne | npi_Deva |
| Uzbek | Yes | Yes | uz | uzn_Latn |
| Mongolian | Yes | Yes | mn | khk_Cyrl |
| Sinhalese | Yes | Yes | si | sin_Sinh |
| Burmese | Yes | Yes | my | mya_Mymr |
| Japanese | Yes | Yes | ja | jpn_Jpan |
| Italian | Yes | - | it | - |

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/health` | Service health check |
| `GET` | `/api/v1/supported-languages` | List all supported languages |
| `POST` | `/api/v1/translate-text` | Text-to-text translation |
| `POST` | `/api/v1/translate-audio` | Full pipeline: Audio → ASR → Translation → TTS |
| `POST` | `/api/v1/chat-audio` | LLM-powered voice chat |
| `GET` | `/docs` | Swagger API documentation |

## Installation

### Prerequisites

- Python 3.10+
- CUDA-capable GPU (recommended)
- ffmpeg (for audio processing)

### Setup

```bash
git clone https://github.com/grusha-shunya/transaltion.git
cd transaltion

pip install -r requirements.txt
```

### Download Models

```bash
# ASR Model (Qwen3-ASR, ~3.8GB)
huggingface-cli download Grushashunyalabsai/qwen3-asr-rakuten-multilingual-18lang \
  --local-dir ./models/qwen3-asr

# Translation Model (NLLB v4 CT2 INT8, ~1.4GB)
huggingface-cli download Grushashunyalabsai/nllb-v4-multilang-ct2-int8 \
  --local-dir ./models/nllb-v4
```

### Configuration

Edit `config.yaml`:

```yaml
asr:
  model_path: "./models/qwen3-asr"
  device: "cuda"

translation:
  model_path: "./models/nllb-v4"
  device: "cuda"

indian_translation:
  model_path: "./models/nllb-v4"
  device: "cuda"

tts:
  api_key: "your_cartesia_api_key"
```

## Running

```bash
# Direct
python3 main.py

# Or with uvicorn
uvicorn api.main:app --host 0.0.0.0 --port 8002
```

## API Usage Examples

### Text Translation

```bash
curl -X POST http://localhost:8002/api/v1/translate-text \
  -H "Content-Type: application/json" \
  -d '{
    "text": "こんにちは、今日はお元気ですか？",
    "source_lang": "ja",
    "target_lang": "en"
  }'
```

Response:
```json
{
  "status": "success",
  "translated_text": "Hello, are you feeling well today?",
  "processing_time_ms": 86.36
}
```

### Audio Translation (SSE Streaming)

```bash
curl -X POST http://localhost:8002/api/v1/translate-audio \
  -F "audio=@recording.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "speaker_gender=female"
```

### Supported Languages

```bash
curl http://localhost:8002/api/v1/supported-languages
```

## Deployment

Systemd service files are provided in `service-files/`:

```bash
# Install and start the service
sudo bash service-files/service-setup.sh

# Manage the service
sudo bash service-files/service-control.sh start|stop|restart|status|logs
```

## Project Structure

```
ASR-Translation-TTS/
├── api/
│   ├── main.py                 # FastAPI application
│   ├── endpoints/
│   │   ├── translate.py        # Audio translation endpoint
│   │   ├── text_translate.py   # Text translation endpoint
│   │   ├── chat.py             # LLM chat endpoint
│   │   └── health.py           # Health check
│   └── schemas/                # Pydantic models
├── services/
│   ├── asr_service.py          # Qwen3-ASR service
│   ├── translation_service.py  # NLLB translation service
│   ├── indian_translation_service.py
│   ├── tts_service.py          # Cartesia TTS service
│   ├── audio_processor.py      # Audio format handling
│   └── service_manager.py      # Service lifecycle
├── utils/
│   ├── language_mapper.py      # ISO ↔ NLLB code mapping
│   ├── indian_language_config.py # Language configuration
│   └── config.py               # YAML config loader
├── frontend-demo/              # React frontend
├── service-files/              # Systemd deployment
├── poc_files/                  # Inference examples
├── config.yaml                 # Configuration
├── requirements.txt            # Dependencies
└── main.py                     # Entry point
```

## Features

- **Progressive SSE Streaming** — Real-time updates as each pipeline stage completes
- **Rakuten Term Post-Processing** — 225+ term replacements for Rakuten-specific terminology
- **Hallucination Detection** — Filters ASR hallucinations using length and repetition checks
- **Chunked Translation** — Long text automatically split and translated in chunks
- **Thread-Safe Inference** — Concurrent request handling with inference locks
- **GPU Optimized** — BF16 for ASR, INT8 for translation
- **Auto Language Detection** — ASR auto-detects source language if not specified
