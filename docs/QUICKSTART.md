# Quick Start Guide

## Prerequisites

1. **Python 3.8+** installed
2. **CUDA-capable GPU** (recommended for faster processing)
3. **Cartesia API Key** - Get one from https://cartesia.ai

## Installation Steps

### 1. Install Dependencies

```bash
cd /home/uwcuser/translation-poc
pip install -r requirements.txt
```

### 2. Configure Environment

Create a `.env` file:

```bash
cp .env.example .env
# Edit .env and add your Cartesia API key:
# CARTESIA_API_KEY=your_api_key_here
```

### 3. Verify Model Paths

Check `config.yaml` and ensure model paths are correct:
- ASR model: `/home/uwcuser/shunyalabs_demo/backend/model/medasr-v3-ct2`
- Translation model: `/home/uwcuser/facebook_seamless/ct2_nllb_600m_int8`

### 4. Start the API Server

```bash
python main.py
```

The API will start on `http://localhost:8000`

## Testing the API

### Health Check

```bash
curl http://localhost:8000/health
```

### Translate Audio

```bash
curl -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@0024_001_telephone_11.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "stream=true" \
  --output translated_audio.pcm
```

### View API Documentation

Open in browser: `http://localhost:8000/docs`

## Troubleshooting

### Issue: Module not found

**Solution**: Make sure you're running from the project root directory:
```bash
cd /home/uwcuser/translation-poc
python main.py
```

### Issue: Cartesia API errors

**Solution**: Verify your API key is set correctly:
```bash
export CARTESIA_API_KEY=your_key_here
```

### Issue: Model not found

**Solution**: Update paths in `config.yaml` or set environment variables:
```bash
export ASR_MODEL_PATH=/path/to/your/asr/model
export TRANSLATION_MODEL_PATH=/path/to/your/translation/model
```

### Issue: GPU out of memory

**Solution**: Use CPU mode by updating `config.yaml`:
```yaml
asr:
  device: "cpu"
translation:
  device: "cpu"
```

## Next Steps

- Read `README.md` for detailed documentation
- Check `API_DESIGN_PLAN.md` for architecture details
- Customize voice mappings in `utils/voice_mapper.py`
- Add more language mappings in `utils/language_mapper.py`

