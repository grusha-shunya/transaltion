# Audio Translation API - Comprehensive Design Plan

## 1. Executive Summary

This document outlines a comprehensive, scalable design for an API endpoint that performs end-to-end audio translation: **Audio Input → Transcription (ASR) → Translation → Text-to-Speech → Audio Streaming Response**.

### Core Workflow
```
User Audio (ISO source_lang) 
  → ASR Transcription (source_lang script)
  → NLLB Translation (ISO → lang_script → translation)
  → Cartesia TTS API (SSE streaming, target_lang audio)
  → Stream Audio Response
```

---

## 2. Architecture Overview

### 2.1 High-Level Architecture

```
┌─────────────┐
│   Client    │
└──────┬──────┘
       │ HTTP POST (multipart/form-data)
       │ - audio file
       │ - source_lang
       │ - target_lang
       ▼
┌─────────────────────────────────────┐
│      FastAPI/Flask API Server       │
│  ┌───────────────────────────────┐  │
│  │   Request Handler & Validator │  │
│  └───────────────┬───────────────┘  │
│                  │                   │
│  ┌───────────────▼───────────────┐  │
│  │   Processing Pipeline         │  │
│  │   1. ASR Service              │  │
│  │   2. Translation Service      │  │
│  │   3. TTS Service              │  │
│  └───────────────┬───────────────┘  │
│                  │                   │
│  ┌───────────────▼───────────────┐  │
│  │   Audio Streaming Response    │  │
│  └───────────────────────────────┘  │
└─────────────────────────────────────┘
```

### 2.2 Technology Stack

- **API Framework**: FastAPI (async support, automatic OpenAPI docs, streaming support)
- **ASR**: faster-whisper (WhisperModel) - already in use
- **Translation**: ctranslate2 + transformers (NLLB) - already implemented
- **TTS**: Cartesia API (Server-Sent Events streaming) - replaces Google TTS
- **Audio Processing**: librosa, soundfile, pydub (for format conversion)
- **Streaming**: FastAPI StreamingResponse (proxies Cartesia SSE stream)
- **HTTP Client**: httpx or aiohttp (for async Cartesia API calls)
- **Caching**: Redis (optional, for scalability)
- **Queue System**: Celery + Redis (for async processing, optional)

---

## 3. API Endpoint Design

### 3.1 Endpoint Specification

**Endpoint**: `POST /api/v1/translate-audio`

**Request Format**: `multipart/form-data`

**Request Parameters**:
```json
{
  "audio": "<file>",           // Required: Audio file (wav, mp3, m4a, flac)
  "source_lang": "ja",         // Required: ISO 639-1/639-3 language code (e.g., "ja", "en", "hi")
  "target_lang": "en",         // Required: ISO 639-1/639-3 language code (e.g., "en", "ja", "hi")
  "stream": true               // Optional: Enable streaming (default: true)
}
```

**Note**: 
- Language codes are ISO format (e.g., "ja", "en", "hi") - NOT lang_script format
- Internal mapping converts ISO codes to NLLB lang_script format (e.g., "ja" → "jpn_Jpan")
- Whisper language code is automatically derived from source_lang
- Cartesia voice, model, and generation config are selected internally based on target_lang

**Response Format**:
- **Streaming Mode** (default): `audio/mpeg` or `audio/wav` (chunked transfer encoding)
- **Non-Streaming Mode**: Returns complete audio file

**Response Headers**:
```
Content-Type: audio/pcm or audio/wav (depending on Cartesia output format)
Content-Disposition: attachment; filename="translated_audio.wav"
X-Transcription: <transcribed_text>
X-Translation: <translated_text>
X-Source-Language: <source_lang_iso_code>
X-Target-Language: <target_lang_iso_code>
X-Processing-Time: <total_time_ms>
```

### 3.2 Alternative Endpoint (for flexibility)

**Endpoint**: `POST /api/v1/translate-audio-detailed`

**Response**: JSON with audio data as base64 or separate download link
```json
{
  "status": "success",
  "transcription": "source language text",
  "translation": "target language text",
  "audio_url": "/api/v1/download/<request_id>",
  "audio_base64": "<base64_encoded_audio>",
  "processing_time": {
    "asr": 1.2,
    "translation": 0.15,
    "tts": 0.8,
    "total": 2.15
  }
}
```

---

## 4. Component Breakdown

### 4.1 ASR Service Module (`services/asr_service.py`)

**Responsibilities**:
- Load Whisper model (lazy loading, singleton pattern)
- Accept audio as numpy array (np.array format)
- Validate language code against allowed Whisper languages
- Transcribe audio to text
- Return transcription with confidence scores and segments

**Model Details**:
- **Model Path**: `/home/uwcuser/shunyalabs_demo/backend/model/medasr-v3-ct2`
- **Model Type**: faster-whisper WhisperModel (CTranslate2 format)
- **Device**: CUDA (with CPU fallback)
- **Compute Type**: float16
- **Reference**: See `translation-poc/asr_service.py` for implementation details

**Interface**:
```python
import numpy as np
from faster_whisper import WhisperModel

class ASRService:
    def __init__(self, model_path="/home/uwcuser/shunyalabs_demo/backend/model/medasr-v3-ct2", 
                 device="cuda", compute_type="float16"):
        """
        Initialize ASR service with Whisper model.
        
        Args:
            model_path: Path to CTranslate2 Whisper model
            device: "cuda" or "cpu"
            compute_type: "float16", "float32", "int8", etc.
        """
        self.model = WhisperModel(model_path, device=device, compute_type=compute_type)
        self.allowed_languages = self._load_whisper_languages()
    
    def transcribe(self, audio_array: np.ndarray, language: str = None, 
                   task: str = "transcribe", beam_size: int = 5,
                   condition_on_previous_text: bool = False) -> Dict:
        """
        Transcribe audio from numpy array.
        
        Args:
            audio_array: Audio data as numpy array (1D or 2D, float32, normalized to [-1, 1])
            language: ISO language code (e.g., "ja", "en", "hi") - must be in allowed list
            task: "transcribe" or "translate"
            beam_size: Beam size for decoding (default: 5)
            condition_on_previous_text: Whether to condition on previous text
        
        Returns:
            Dict with keys:
                - text: Full transcribed text
                - language: Detected language code
                - segments: List of segment dicts with start, end, text
                - confidence: Overall confidence score
        """
        # Validate language if provided
        if language and language not in self.allowed_languages:
            raise ValueError(f"Language '{language}' not supported by Whisper model. "
                           f"Allowed languages: {list(self.allowed_languages.keys())}")
        
        # Transcribe
        segments, info = self.model.transcribe(
            audio_array,
            beam_size=beam_size,
            language=language,
            task=task,
            condition_on_previous_text=condition_on_previous_text
        )
        
        # Process segments
        segment_list = []
        full_text = ""
        for segment in segments:
            segment_dict = {
                "start": segment.start,
                "end": segment.end,
                "text": segment.text
            }
            segment_list.append(segment_dict)
            full_text += segment.text
        
        return {
            "text": full_text.strip(),
            "language": info.language,
            "language_probability": info.language_probability,
            "segments": segment_list
        }
    
    def detect_language(self, audio_array: np.ndarray) -> str:
        """
        Detect language from audio array.
        
        Args:
            audio_array: Audio data as numpy array
        
        Returns:
            ISO language code (e.g., "ja", "en")
        """
        segments, info = self.model.transcribe(audio_array, beam_size=1)
        return info.language
    
    def _load_whisper_languages(self) -> Dict[str, str]:
        """
        Load allowed Whisper language codes.
        Reference: translation-poc/whisper_map.txt
        
        Returns:
            Dict mapping ISO codes to language names
        """
        return {
            "en": "english", "zh": "chinese", "de": "german", "es": "spanish",
            "ru": "russian", "ko": "korean", "fr": "french", "ja": "japanese",
            "pt": "portuguese", "tr": "turkish", "pl": "polish", "ca": "catalan",
            "nl": "dutch", "ar": "arabic", "sv": "swedish", "it": "italian",
            "id": "indonesian", "hi": "hindi", "fi": "finnish", "vi": "vietnamese",
            "he": "hebrew", "uk": "ukrainian", "el": "greek", "ms": "malay",
            "cs": "czech", "ro": "romanian", "da": "danish", "hu": "hungarian",
            "ta": "tamil", "no": "norwegian", "th": "thai", "ur": "urdu",
            "hr": "croatian", "bg": "bulgarian", "lt": "lithuanian", "la": "latin",
            "mi": "maori", "ml": "malayalam", "cy": "welsh", "sk": "slovak",
            "te": "telugu", "fa": "persian", "lv": "latvian", "bn": "bengali",
            "sr": "serbian", "az": "azerbaijani", "sl": "slovenian", "kn": "kannada",
            "et": "estonian", "mk": "macedonian", "br": "breton", "eu": "basque",
            "is": "icelandic", "hy": "armenian", "ne": "nepali", "mn": "mongolian",
            "bs": "bosnian", "kk": "kazakh", "sq": "albanian", "sw": "swahili",
            "gl": "galician", "mr": "marathi", "pa": "punjabi", "si": "sinhala",
            "km": "khmer", "sn": "shona", "yo": "yoruba", "so": "somali",
            "af": "afrikaans", "oc": "occitan", "ka": "georgian", "be": "belarusian",
            "tg": "tajik", "sd": "sindhi", "gu": "gujarati", "am": "amharic",
            "yi": "yiddish", "lo": "lao", "uz": "uzbek", "fo": "faroese",
            "ht": "haitian creole", "ps": "pashto", "tk": "turkmen", "nn": "nynorsk",
            "mt": "maltese", "sa": "sanskrit", "lb": "luxembourgish", "my": "myanmar",
            "bo": "tibetan", "tl": "tagalog", "mg": "malagasy", "as": "assamese",
            "tt": "tatar", "haw": "hawaiian", "ln": "lingala", "ha": "hausa",
            "ba": "bashkir", "jw": "javanese", "su": "sundanese", "yue": "cantonese"
        }
    
    def is_language_supported(self, language_code: str) -> bool:
        """
        Check if language code is supported by Whisper model.
        
        Args:
            language_code: ISO language code
        
        Returns:
            True if supported, False otherwise
        """
        return language_code.lower() in self.allowed_languages
```

**Key Features**:
- **Audio Format**: Accepts numpy array (np.ndarray), not file paths
- **Model Caching**: Load model once, reuse across requests (singleton pattern)
- **Language Validation**: Validates language codes against Whisper's allowed languages
- **Language Detection**: Can detect language automatically if not provided
- **Segment Information**: Returns detailed segment information (start, end, text)
- **Error Handling**: Raises ValueError for unsupported languages
- **Reference Implementation**: Based on `translation-poc/asr_service.py`

**Audio Preprocessing Requirements**:
- Audio must be converted to numpy array format before calling `transcribe()`
- Expected format: `np.ndarray` with dtype `float32` or `float64`
- Audio should be normalized to range [-1.0, 1.0]
- Sample rate: Model expects 16kHz (will be resampled automatically if needed)
- Channels: Mono (will be converted if stereo)

### 4.2 Translation Service Module (`services/translation_service.py`)

**Responsibilities**:
- Wrap existing `NLLBTranslator` class
- Handle language code mapping (Whisper → NLLB codes)
- Batch translation support
- Caching translations (optional)

**Interface**:
```python
class TranslationService:
    def __init__(self, model_path, tokenizer_name, device="cuda")
    def translate(self, text, src_lang, tgt_lang) -> Tuple[str, float]
    def translate_batch(self, texts, src_lang, tgt_lang) -> List[Tuple[str, float]]
```

**Language Code Mapping**:
- Create mapping utility: `Whisper codes → NLLB codes`
- Example: `"ja" → "jpn_Jpan"`, `"hi" → "hin_Deva"`

**Logging**:
- Logs translation start/complete with language codes
- Logs input/output text lengths
- Logs processing time and latency
- Logs language code mappings

### 4.3 TTS Service Module (`services/tts_service.py`)

**Responsibilities**:
- Initialize Cartesia API client (HTTP client with API key)
- Convert text to audio using Cartesia SSE endpoint
- Handle voice selection (voice ID mapping)
- Support Cartesia audio formats (PCM formats: pcm_f32le, pcm_s16le, etc.)
- Stream TTS audio via Server-Sent Events (SSE)
- Map ISO language codes to Cartesia supported languages

**Interface**:
```python
class TTSService:
    def __init__(self, api_key: str, api_version: str = "2025-04-16")
    async def synthesize_stream(self, text: str, target_lang_iso: str) -> AsyncIterator[bytes]
    def get_voice_config(self, target_lang_iso: str) -> Dict
    def map_iso_to_cartesia_lang(self, iso_code: str) -> str
```

**Key Features**:
- Language code mapping: `ISO codes → Cartesia language codes`
- Voice ID mapping: Internal mapping based on target language (see Voice Mapping section)
- SSE streaming: Handle Server-Sent Events from Cartesia API
- Audio format conversion: Convert Cartesia PCM formats to standard formats if needed
- Voice selection logic: Auto-select voice based on target language (internal, not exposed)
- Error handling: Handle Cartesia API errors and rate limits
- **Logging**: Logs voice configuration selection, Cartesia API request details, streaming start/completion, chunk processing, and API response times

### 4.4 Audio Processing Module (`services/audio_processor.py`)

**Responsibilities**:
- Audio format validation
- Convert audio file/bytes to numpy array format (for ASR)
- Audio normalization (to [-1, 1] range)
- Sample rate conversion (to 16kHz)
- Channel conversion (to mono)
- Duration validation
- Audio chunking for streaming
- **Logging**: Logs audio validation results, format conversion details, sample rate/channel conversions, normalization results, and processing times

**Interface**:
```python
import numpy as np
import librosa
import io

class AudioProcessor:
    def validate_audio(self, audio_bytes, max_duration=300) -> bool:
        """
        Validate audio file.
        
        Args:
            audio_bytes: Audio file bytes
            max_duration: Maximum duration in seconds
        
        Returns:
            True if valid, raises ValueError if invalid
        """
        # Load audio to check duration
        audio_array, sr = librosa.load(io.BytesIO(audio_bytes), sr=None)
        duration = len(audio_array) / sr
        
        if duration > max_duration:
            raise ValueError(f"Audio duration ({duration}s) exceeds maximum ({max_duration}s)")
        
        return True
    
    def file_to_numpy(self, audio_bytes, target_sr=16000) -> np.ndarray:
        """
        Convert audio file bytes to numpy array format for ASR.
        
        Args:
            audio_bytes: Audio file bytes (wav, mp3, m4a, flac, etc.)
            target_sr: Target sample rate (default: 16000 for Whisper)
        
        Returns:
            numpy array (float32, normalized to [-1, 1], mono, 16kHz)
        """
        # Load audio file
        audio_array, sr = librosa.load(
            io.BytesIO(audio_bytes),
            sr=target_sr,  # Resample to target sample rate
            mono=True      # Convert to mono
        )
        
        # Normalize to [-1, 1] range
        if audio_array.max() > 1.0 or audio_array.min() < -1.0:
            audio_array = librosa.util.normalize(audio_array)
        
        # Convert to float32
        return audio_array.astype(np.float32)
    
    def normalize_audio(self, audio_array: np.ndarray) -> np.ndarray:
        """
        Normalize audio array to [-1, 1] range.
        
        Args:
            audio_array: Audio numpy array
        
        Returns:
            Normalized audio array
        """
        return librosa.util.normalize(audio_array)
    
    def chunk_audio(self, audio_bytes, chunk_size=8192) -> Iterator[bytes]:
        """
        Chunk audio bytes for streaming.
        
        Args:
            audio_bytes: Audio bytes
            chunk_size: Chunk size in bytes
        
        Yields:
            Audio chunks
        """
        for i in range(0, len(audio_bytes), chunk_size):
            yield audio_bytes[i:i + chunk_size]
```

### 4.5 Main API Handler (`api/endpoints/translate.py`)

**Responsibilities**:
- Request validation
- Orchestrate pipeline: ASR → Translation → TTS
- Handle streaming response
- Error handling and logging
- Request/response logging

**Pipeline Flow**:
```python
import numpy as np
import librosa
import time
import uuid
import logging

logger = logging.getLogger(__name__)

async def translate_audio_endpoint(audio_file, source_lang_iso, target_lang_iso, ...):
    request_id = str(uuid.uuid4())
    start_time = time.time()
    
    try:
        # 1. Log request received
        logger.info("request_received", extra={
            "request_id": request_id,
            "source_lang": source_lang_iso,
            "target_lang": target_lang_iso,
            "audio_filename": audio_file.filename,
            "content_type": audio_file.content_type
        })
        
        # 2. Validate and preprocess audio
        logger.info("audio_preprocessing_start", extra={
            "request_id": request_id,
            "step": "audio_preprocessing"
        })
        
        audio_bytes = await audio_file.read()
        logger.debug("audio_loaded", extra={
            "request_id": request_id,
            "step": "audio_load",
            "audio_size_bytes": len(audio_bytes)
        })
        
        # Convert uploaded audio file to numpy array
        audio_array, sample_rate = librosa.load(
            io.BytesIO(audio_bytes), 
            sr=16000,  # Resample to 16kHz
            mono=True  # Convert to mono
        )
        # Normalize to [-1, 1] range
        audio_array = audio_array.astype(np.float32)
        
        logger.info("audio_preprocessing_complete", extra={
            "request_id": request_id,
            "step": "audio_preprocessing",
            "duration_seconds": len(audio_array) / 16000,
            "array_shape": audio_array.shape,
            "array_dtype": str(audio_array.dtype)
        })
        
        # 3. Validate source language is supported by Whisper
        logger.info("language_validation_start", extra={
            "request_id": request_id,
            "step": "language_validation",
            "source_lang_iso": source_lang_iso
        })
        
        if not asr_service.is_language_supported(source_lang_iso):
            logger.error("unsupported_whisper_language", extra={
                "request_id": request_id,
                "step": "language_validation",
                "source_lang_iso": source_lang_iso,
                "error": "Language not supported by Whisper model"
            })
            raise ValueError(f"Source language '{source_lang_iso}' not supported by ASR model")
        
        logger.info("language_validation_complete", extra={
            "request_id": request_id,
            "step": "language_validation",
            "source_lang_iso": source_lang_iso,
            "is_supported": True
        })
        
        # 4. Map ISO codes to lang_script format (for NLLB)
        logger.info("language_mapping_start", extra={
            "request_id": request_id,
            "step": "language_mapping"
        })
        
        source_lang_nllb = iso_to_nllb(source_lang_iso)
        target_lang_nllb = iso_to_nllb(target_lang_iso)
        cartesia_lang = iso_to_cartesia(target_lang_iso)
        
        logger.info("language_mapping_complete", extra={
            "request_id": request_id,
            "step": "language_mapping",
            "source_nllb": source_lang_nllb,
            "target_nllb": target_lang_nllb,
            "cartesia_lang": cartesia_lang
        })
        
        # 5. ASR (pass numpy array, use source_lang_iso as Whisper language code)
        logger.info("asr_processing_start", extra={
            "request_id": request_id,
            "step": "asr",
            "source_lang_iso": source_lang_iso
        })
        
        asr_start = time.time()
        transcription_result = asr_service.transcribe(
            audio_array, 
            language=source_lang_iso,
            beam_size=5,
            task="transcribe",
            condition_on_previous_text=False
        )
        asr_time = time.time() - asr_start
        
        logger.info("asr_processing_complete", extra={
            "request_id": request_id,
            "step": "asr",
            "transcription_preview": transcription_result['text'][:100],
            "detected_language": transcription_result.get('language'),
            "num_segments": len(transcription_result.get('segments', [])),
            "processing_time_ms": asr_time * 1000
        })
        
        # 6. Translation (using lang_script codes)
        logger.info("translation_start", extra={
            "request_id": request_id,
            "step": "translation",
            "source_nllb": source_lang_nllb,
            "target_nllb": target_lang_nllb
        })
        
        translation_start = time.time()
        translation_result = translation_service.translate(
            transcription_result['text'], 
            source_lang_nllb, 
            target_lang_nllb
        )
        translation_time = time.time() - translation_start
        
        logger.info("translation_complete", extra={
            "request_id": request_id,
            "step": "translation",
            "translated_text_preview": translation_result[0][:100],
            "processing_time_ms": translation_time * 1000
        })
        
        # 7. TTS (using Cartesia SSE, voice selected internally)
        logger.info("tts_processing_start", extra={
            "request_id": request_id,
            "step": "tts",
            "target_lang_iso": target_lang_iso,
            "cartesia_lang": cartesia_lang
        })
        
        tts_start = time.time()
        if stream:
            logger.info("tts_streaming_start", extra={
                "request_id": request_id,
                "step": "tts_streaming",
                "streaming_enabled": True
            })
            return stream_cartesia_tts(translation_result[0], target_lang_iso, request_id)
        else:
            audio_bytes = await tts_service.synthesize_stream(translation_result[0], target_lang_iso)
            tts_time = time.time() - tts_start
            
            logger.info("tts_processing_complete", extra={
                "request_id": request_id,
                "step": "tts",
                "audio_size_bytes": len(audio_bytes),
                "processing_time_ms": tts_time * 1000
            })
            
            total_time = time.time() - start_time
            logger.info("response_complete", extra={
                "request_id": request_id,
                "step": "response_complete",
                "total_processing_time_ms": total_time * 1000,
                "asr_time_ms": asr_time * 1000,
                "translation_time_ms": translation_time * 1000,
                "tts_time_ms": tts_time * 1000,
                "status": "success"
            })
            
            return audio_bytes
            
    except Exception as e:
        error_time = time.time() - start_time
        logger.error("workflow_error", extra={
            "request_id": request_id,
            "step": "error",
            "error_type": type(e).__name__,
            "error_message": str(e),
            "processing_time_before_error_ms": error_time * 1000
        }, exc_info=True)
        return error_response(e)
```

---

## 5. Data Flow & Processing Pipeline

### 5.1 Detailed Pipeline Steps

```
1. REQUEST RECEIVED
   ├─ Validate audio file (size, format, duration)
   ├─ Validate ISO language codes
   └─ Extract parameters (source_lang_iso, target_lang_iso)

2. LANGUAGE CODE MAPPING
   ├─ Map ISO source_lang → NLLB lang_script format
   ├─ Map ISO target_lang → NLLB lang_script format
   └─ Map ISO target_lang → Cartesia language code

3. AUDIO PREPROCESSING
   ├─ Validate audio file (size, format, duration)
   ├─ Convert audio file bytes to numpy array (np.ndarray)
   ├─ Resample to 16kHz (if needed)
   ├─ Convert to mono channel (if stereo)
   ├─ Normalize to [-1, 1] range
   └─ Convert to float32 dtype

4. ASR PROCESSING
   ├─ Convert audio file to numpy array (np.ndarray format)
   ├─ Preprocess audio (resample to 16kHz, convert to mono, normalize)
   ├─ Validate source_lang_iso is in Whisper allowed languages
   ├─ Load Whisper model (medasr-v3-ct2) if not loaded
   ├─ Use source_lang_iso as Whisper language code
   ├─ Transcribe audio array → text
   └─ Return: {text, language, language_probability, segments}

5. TRANSLATION PROCESSING
   ├─ Translate text using NLLB (source_lang_nllb → target_lang_nllb)
   └─ Return: {translated_text, latency}

6. TTS PROCESSING
   ├─ Get Cartesia voice config from internal mapping (based on target_lang_iso)
   ├─ Call Cartesia SSE API endpoint
   ├─ Stream audio chunks from Cartesia SSE response
   └─ Return: audio_stream (proxied from Cartesia)

7. RESPONSE STREAMING
   ├─ Set appropriate headers
   ├─ Stream audio chunks from Cartesia SSE
   └─ Include metadata headers (transcription, translation, ISO codes)
```

### 5.2 Streaming Strategy

**Option A: Full Pipeline, Stream Output** (Recommended)
- Process entire pipeline first
- Stream final audio file in chunks
- Pros: Simpler, predictable
- Cons: Higher latency before first byte

**Option B: Chunked Processing** (Advanced)
- Process audio in chunks (ASR → Translation → TTS per chunk)
- Stream TTS audio as it's generated
- Pros: Lower time-to-first-byte
- Cons: Complex, may lose context

**Recommendation**: Start with Option A, optimize to Option B if needed.

---

## 6. Scalability Considerations

### 6.1 Horizontal Scaling

**Stateless Design**:
- All services are stateless (no shared state)
- Model loading: Use singleton pattern per process
- Can deploy multiple API instances behind load balancer

**Model Loading Strategy**:
- **Option 1**: Load models on startup (faster inference, higher memory)
- **Option 2**: Lazy loading (lower memory, slower first request)
- **Option 3**: Model server (separate service, gRPC/HTTP)

**Recommendation**: 
- Development: Lazy loading
- Production: Pre-load models on startup + health checks

### 6.2 Caching Strategy

**Translation Caching**:
- Cache: `(source_text, src_lang, tgt_lang) → translated_text`
- Use Redis for distributed caching
- TTL: 24 hours (configurable)

**TTS Caching**:
- Cache: `(text, language_code, voice) → audio_bytes`
- Use Redis or file-based cache
- TTL: 7 days (audio files are larger)

**ASR Caching**:
- Generally not recommended (audio files vary)
- Could cache identical audio files (hash-based)

### 6.3 Async Processing (Optional)

**For High Load**:
- Use Celery for background processing
- API returns job ID immediately
- Client polls for result or uses WebSocket
- Benefits: Better for long audio files, prevents timeouts

**Implementation**:
```
POST /api/v1/translate-audio-async
→ Returns: {job_id: "abc123", status: "processing"}

GET /api/v1/job/{job_id}
→ Returns: {status: "completed", audio_url: "...", ...}
```

### 6.4 Rate Limiting

- Implement per-user/IP rate limiting
- Use Redis for distributed rate limiting
- Configurable limits (requests per minute/hour)

### 6.5 Resource Management

**GPU Management**:
- Model quantization (already using int8 for translation)
- Batch processing when possible
- GPU memory monitoring

**Memory Management**:
- Clean up temporary files
- Limit concurrent requests per instance
- Use connection pooling for external APIs

---

## 7. Error Handling & Validation

### 7.1 Input Validation

**Audio File Validation**:
- File size limit: 50MB (configurable)
- Duration limit: 5 minutes (configurable)
- Format validation: wav, mp3, m4a, flac, ogg (supported by librosa)
- Audio quality checks (sample rate, channels)
- Conversion to numpy array format (float32, normalized, mono, 16kHz)

**Language Code Validation**:
- Validate ISO language codes (against known list)
- Check if ISO code can be mapped to NLLB lang_script format
- Check if ISO code is supported by Cartesia TTS
- Provide helpful error messages for invalid codes

### 7.2 Error Response Format

```json
{
  "error": {
    "code": "INVALID_AUDIO_FORMAT",
    "message": "Unsupported audio format. Supported: wav, mp3, m4a, flac",
    "details": {}
  }
}
```

**Error Codes**:
- `INVALID_AUDIO_FORMAT`
- `AUDIO_TOO_LARGE`
- `AUDIO_TOO_LONG`
- `INVALID_LANGUAGE_CODE`
- `UNSUPPORTED_WHISPER_LANGUAGE` - Source language not supported by Whisper model
- `ASR_FAILED`
- `TRANSLATION_FAILED`
- `TTS_FAILED`
- `RATE_LIMIT_EXCEEDED`
- `INTERNAL_ERROR`

### 7.3 Retry Logic

- **ASR**: Retry once on failure (model loading issues)
- **Translation**: No retry (deterministic)
- **TTS**: Retry with exponential backoff (API rate limits)

---

## 8. Performance Optimization

### 8.1 Latency Targets

- **ASR**: < 2 seconds (for 30-second audio)
- **Translation**: < 200ms (already optimized)
- **TTS**: < 1-2 seconds (Cartesia API, streaming starts immediately)
- **Total**: < 4 seconds (for 30-second audio, first byte streaming)

### 8.2 Optimization Strategies

**Model Optimization**:
- ✅ Translation: Already using int8 quantization
- ASR: Use smaller Whisper model if acceptable quality trade-off
- Consider model distillation for production

**Parallel Processing**:
- If processing multiple requests: Use async/await
- Batch translation requests when possible

**Audio Optimization**:
- Pre-process audio in parallel with model loading
- Use efficient audio formats (WAV for processing, MP3 for response)

**Connection Pooling**:
- HTTP connection pooling for Cartesia API (httpx/aiohttp)
- Reuse HTTP client sessions for SSE connections

---

## 9. Security Considerations

### 9.1 Authentication & Authorization

**API Keys** (Recommended for MVP):
- Simple API key authentication
- Store keys in environment variables or secure vault

**OAuth2/JWT** (For production):
- User authentication
- Rate limiting per user
- Usage tracking

### 9.2 Data Privacy

- **Audio Files**: Don't store audio files permanently (delete after processing)
- **Transcriptions**: Don't log sensitive transcriptions
- **Compliance**: Consider GDPR/data privacy requirements

### 9.3 Input Sanitization

- Validate all inputs
- Prevent path traversal attacks
- Limit file uploads (size, type)

### 9.4 Credentials Management

- Store Cartesia API key securely (environment variables, secrets manager)
- Rotate API keys regularly
- Use API key authentication with Cartesia

---

## 10. Monitoring & Logging

### 10.1 Logging Strategy

**Structured Logging** (JSON format):
```json
{
  "timestamp": "2024-01-01T12:00:00Z",
  "level": "INFO",
  "service": "translate_api",
  "request_id": "abc123",
  "event": "translation_complete",
  "metrics": {
    "asr_time": 1.2,
    "translation_time": 0.15,
    "tts_time": 0.8
  }
}
```

**Log Levels**:
- ERROR: Failures, exceptions
- WARN: Rate limits, degraded performance
- INFO: Request processing, metrics, workflow steps
- DEBUG: Detailed pipeline steps, intermediate values

### 10.2 Comprehensive Workflow Logging

Every step of the workflow must be logged to enable debugging and performance analysis. Below are the logging points for each stage:

#### 10.2.1 Request Reception & Validation

```python
logger.info("request_received", extra={
    "request_id": request_id,
    "source_lang": source_lang_iso,
    "target_lang": target_lang_iso,
    "audio_size_bytes": len(audio_bytes),
    "audio_filename": audio_file.filename,
    "content_type": audio_file.content_type
})

logger.debug("request_validation_start", extra={
    "request_id": request_id,
    "step": "validation"
})
```

#### 10.2.2 Audio Preprocessing

```python
logger.info("audio_preprocessing_start", extra={
    "request_id": request_id,
    "step": "audio_preprocessing",
    "audio_size_bytes": len(audio_bytes),
    "audio_format": detected_format
})

logger.debug("audio_validation", extra={
    "request_id": request_id,
    "step": "audio_validation",
    "duration_seconds": duration,
    "sample_rate": original_sr,
    "channels": num_channels,
    "max_duration_allowed": max_duration
})

logger.info("audio_conversion_start", extra={
    "request_id": request_id,
    "step": "audio_to_numpy",
    "target_sample_rate": 16000,
    "target_channels": "mono"
})

logger.info("audio_preprocessing_complete", extra={
    "request_id": request_id,
    "step": "audio_preprocessing",
    "duration_seconds": duration,
    "final_sample_rate": 16000,
    "array_shape": audio_array.shape,
    "array_dtype": str(audio_array.dtype),
    "processing_time_ms": preprocessing_time * 1000
})
```

#### 10.2.3 Language Code Mapping

```python
logger.info("language_mapping_start", extra={
    "request_id": request_id,
    "step": "language_mapping",
    "source_lang_iso": source_lang_iso,
    "target_lang_iso": target_lang_iso
})

logger.debug("iso_to_nllb_mapping", extra={
    "request_id": request_id,
    "step": "iso_to_nllb",
    "source_iso": source_lang_iso,
    "source_nllb": source_lang_nllb,
    "target_iso": target_lang_iso,
    "target_nllb": target_lang_nllb
})

logger.debug("iso_to_cartesia_mapping", extra={
    "request_id": request_id,
    "step": "iso_to_cartesia",
    "target_iso": target_lang_iso,
    "cartesia_lang": cartesia_lang
})

logger.info("language_mapping_complete", extra={
    "request_id": request_id,
    "step": "language_mapping",
    "source_nllb": source_lang_nllb,
    "target_nllb": target_lang_nllb,
    "cartesia_lang": cartesia_lang
})
```

#### 10.2.4 Language Validation

```python
logger.info("language_validation_start", extra={
    "request_id": request_id,
    "step": "language_validation",
    "source_lang_iso": source_lang_iso
})

logger.debug("whisper_language_check", extra={
    "request_id": request_id,
    "step": "whisper_language_validation",
    "source_lang_iso": source_lang_iso,
    "is_supported": is_supported,
    "whisper_language_name": whisper_language_name
})

if not is_supported:
    logger.error("unsupported_whisper_language", extra={
        "request_id": request_id,
        "step": "language_validation",
        "source_lang_iso": source_lang_iso,
        "error": "Language not supported by Whisper model"
    })
```

#### 10.2.5 ASR Processing

```python
logger.info("asr_processing_start", extra={
    "request_id": request_id,
    "step": "asr",
    "source_lang_iso": source_lang_iso,
    "audio_duration_seconds": audio_duration,
    "audio_shape": audio_array.shape
})

logger.debug("asr_model_loading", extra={
    "request_id": request_id,
    "step": "asr_model_load",
    "model_path": model_path,
    "device": device,
    "compute_type": compute_type,
    "model_already_loaded": model_loaded
})

logger.debug("asr_transcription_params", extra={
    "request_id": request_id,
    "step": "asr_transcribe",
    "language": source_lang_iso,
    "beam_size": beam_size,
    "task": task,
    "condition_on_previous_text": condition_on_previous_text
})

logger.info("asr_processing_complete", extra={
    "request_id": request_id,
    "step": "asr",
    "transcription": transcription_text[:100] + "..." if len(transcription_text) > 100 else transcription_text,  # Truncate for logging
    "detected_language": detected_language,
    "language_probability": language_probability,
    "num_segments": len(segments),
    "processing_time_ms": asr_time * 1000,
    "transcription_length_chars": len(transcription_text)
})

logger.debug("asr_segments", extra={
    "request_id": request_id,
    "step": "asr_segments",
    "segments": [
        {"start": s["start"], "end": s["end"], "text": s["text"][:50]}
        for s in segments[:10]  # Log first 10 segments
    ]
})
```

#### 10.2.6 Translation Processing

```python
logger.info("translation_start", extra={
    "request_id": request_id,
    "step": "translation",
    "source_nllb": source_lang_nllb,
    "target_nllb": target_lang_nllb,
    "input_text_length": len(transcription_text)
})

logger.debug("translation_params", extra={
    "request_id": request_id,
    "step": "translation_params",
    "source_nllb": source_lang_nllb,
    "target_nllb": target_lang_nllb,
    "input_text_preview": transcription_text[:100]
})

logger.info("translation_complete", extra={
    "request_id": request_id,
    "step": "translation",
    "translated_text": translated_text[:100] + "..." if len(translated_text) > 100 else translated_text,  # Truncate
    "input_length_chars": len(transcription_text),
    "output_length_chars": len(translated_text),
    "processing_time_ms": translation_time * 1000,
    "latency_ms": translation_latency * 1000
})
```

#### 10.2.7 TTS Processing

```python
logger.info("tts_processing_start", extra={
    "request_id": request_id,
    "step": "tts",
    "target_lang_iso": target_lang_iso,
    "cartesia_lang": cartesia_lang,
    "input_text_length": len(translated_text)
})

logger.debug("tts_voice_config", extra={
    "request_id": request_id,
    "step": "tts_voice_selection",
    "target_lang_iso": target_lang_iso,
    "voice_id": voice_config["voice_id"],
    "model_id": voice_config["model_id"],
    "emotion": voice_config["emotion"],
    "speed": voice_config["speed"],
    "volume": voice_config["volume"]
})

logger.debug("tts_cartesia_request", extra={
    "request_id": request_id,
    "step": "tts_cartesia_api_call",
    "api_endpoint": "https://api.cartesia.ai/tts/sse",
    "model_id": voice_config["model_id"],
    "language": cartesia_lang,
    "text_length": len(translated_text)
})

logger.info("tts_streaming_start", extra={
    "request_id": request_id,
    "step": "tts_streaming",
    "streaming_enabled": stream
})

logger.debug("tts_chunk_received", extra={
    "request_id": request_id,
    "step": "tts_chunk",
    "chunk_size_bytes": len(chunk),
    "chunk_index": chunk_index
})

logger.info("tts_processing_complete", extra={
    "request_id": request_id,
    "step": "tts",
    "total_audio_chunks": total_chunks,
    "total_audio_bytes": total_audio_size,
    "processing_time_ms": tts_time * 1000,
    "streaming": stream
})
```

#### 10.2.8 Response Streaming

```python
logger.info("response_streaming_start", extra={
    "request_id": request_id,
    "step": "response_streaming",
    "content_type": content_type,
    "streaming": True
})

logger.debug("response_headers", extra={
    "request_id": request_id,
    "step": "response_headers",
    "headers": {
        "X-Transcription": transcription_text[:50] + "...",
        "X-Translation": translated_text[:50] + "...",
        "X-Source-Language": source_lang_iso,
        "X-Target-Language": target_lang_iso
    }
})

logger.info("response_complete", extra={
    "request_id": request_id,
    "step": "response_complete",
    "total_processing_time_ms": total_time * 1000,
    "status": "success"
})
```

#### 10.2.9 Error Logging

```python
logger.error("workflow_error", extra={
    "request_id": request_id,
    "step": failed_step,
    "error_type": type(e).__name__,
    "error_message": str(e),
    "error_traceback": traceback.format_exc(),
    "failed_at": failed_step,
    "processing_time_before_error_ms": time_before_error * 1000
}, exc_info=True)
```

### 10.3 Logging Implementation Requirements

**Each Service Module Must Log**:

1. **ASR Service**:
   - Model loading (first time only)
   - Language validation results
   - Transcription start/complete
   - Detected language and confidence
   - Processing time

2. **Translation Service**:
   - Translation start/complete
   - Input/output text lengths
   - Processing time and latency
   - Language code mappings

3. **TTS Service**:
   - Voice configuration selection
   - Cartesia API request details
   - Streaming start/completion
   - Chunk processing (if streaming)
   - API response times

4. **Audio Processor**:
   - Audio validation results
   - Format conversion details
   - Sample rate/channel conversions
   - Normalization results

5. **Main API Handler**:
   - Request received
   - Each pipeline step start/complete
   - Total processing time
   - Response status

### 10.4 Logging Best Practices

- **Request ID**: Every log entry must include `request_id` for traceability
- **Step Identification**: Include `step` field to identify workflow stage
- **Timing**: Log processing times for each step (in milliseconds)
- **Data Truncation**: Truncate long text fields (transcriptions, translations) to first 100 chars in logs
- **Sensitive Data**: Don't log full transcriptions/translations in production (use previews)
- **Error Context**: Include full context when logging errors (step, input data, error details)
- **Performance Metrics**: Log metrics for performance analysis (latency, throughput)
- **Structured Format**: Use JSON structured logging for easy parsing and analysis

### 10.5 Metrics to Track

- Request count (per endpoint)
- Latency (p50, p95, p99) for each workflow step
- Error rate (by step)
- Model loading time
- Cache hit rate
- Audio processing time (by stage)
- API usage (by user/IP)
- **Workflow Step Metrics**:
  - Audio preprocessing time
  - Language validation time
  - Language mapping time
  - ASR processing time
  - Translation processing time
  - TTS processing time
  - Total end-to-end time

### 10.6 Health Checks

**Endpoint**: `GET /health`

**Response**:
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

---

## 11. Testing Strategy

### 11.1 Unit Tests

- ASR service (mock Whisper)
- Translation service (mock NLLB)
- TTS service (mock Cartesia API)
- Audio processor
- Language code mappers
- Voice mapper

### 11.2 Integration Tests

- End-to-end pipeline (with test audio files)
- Error scenarios
- Streaming response validation

### 11.3 Load Tests

- Concurrent request handling
- Rate limiting validation
- Memory leak detection
- GPU utilization under load

### 11.4 Test Data

- Create test audio files (multiple languages, formats)
- Test language pairs
- Edge cases (empty audio, very long audio, etc.)

---

## 12. Deployment Architecture

### 12.1 Development Setup

```
- Local development with Docker Compose
- Models mounted as volumes
- Environment variables for configuration
```

### 12.2 Production Deployment

**Option A: Single Server** (MVP)
- API server + models on same machine
- GPU-enabled instance
- Nginx reverse proxy
- Simple and cost-effective

**Option B: Microservices** (Scalable)
- API Gateway (Kong/Nginx)
- ASR Service (separate container)
- Translation Service (separate container)
- TTS Service (API calls to Cartesia)
- Redis (caching)
- Load balancer

**Recommendation**: Start with Option A, migrate to Option B as needed.

### 12.3 Containerization

**Dockerfile Structure**:
```dockerfile
- Base image: CUDA-enabled Python
- Install dependencies
- Copy model files (or download on startup)
- Copy application code
- Expose port
- Health check
```

**Docker Compose** (Development):
```yaml
services:
  api:
    build: .
    ports: ["8000:8000"]
    volumes: [models, audio_cache]
    environment: [API_KEY, CARTESIA_API_KEY]
  
  redis: # Optional
    image: redis
```

---

## 13. Configuration Management

### 13.1 Configuration File (`config.yaml`)

```yaml
api:
  host: "0.0.0.0"
  port: 8000
  workers: 4
  max_request_size: 52428800  # 50MB

asr:
  model_path: "/home/uwcuser/shunyalabs_demo/backend/model/medasr-v3-ct2"
  device: "cuda"
  compute_type: "float16"
  beam_size: 5
  task: "transcribe"
  condition_on_previous_text: false
  allowed_languages_file: "translation-poc/whisper_map.txt"  # Reference file

translation:
  model_path: "/path/to/nllb/model"
  tokenizer_name: "facebook/nllb-200-distilled-600M"
  device: "cuda"
  compute_type: "int8"

tts:
  api_key: "${CARTESIA_API_KEY}"  # From environment variable
  api_version: "2025-04-16"
  api_base_url: "https://api.cartesia.ai"
  default_model_id: "sonic-english"  # Default model, can be overridden
  default_output_format:
    container: "raw"
    encoding: "pcm_f32le"
    sample_rate: 24000
  default_generation_config:
    volume: 1.0
    speed: 1.0
    emotion: "neutral"

audio:
  max_duration: 300  # seconds
  supported_formats: ["wav", "mp3", "m4a", "flac", "ogg"]
  target_sample_rate: 16000

caching:
  enabled: true
  redis_url: "redis://localhost:6379"
  translation_ttl: 86400
  tts_ttl: 604800

rate_limiting:
  enabled: true
  requests_per_minute: 60
```

### 13.2 Environment Variables

- `CARTESIA_API_KEY` (required: Cartesia API authentication key)
- `API_KEY` (for API authentication)
- `REDIS_URL` (optional: for caching)
- `LOG_LEVEL` (optional: logging level)

---

## 14. File Structure

```
translation-poc/
├── api/
│   ├── __init__.py
│   ├── main.py                 # FastAPI app initialization
│   ├── endpoints/
│   │   ├── __init__.py
│   │   ├── translate.py       # Main translation endpoint
│   │   └── health.py          # Health check endpoint
│   ├── middleware/
│   │   ├── __init__.py
│   │   ├── auth.py            # Authentication
│   │   ├── rate_limit.py      # Rate limiting
│   │   └── logging.py         # Request logging
│   └── schemas/
│       ├── __init__.py
│       ├── request.py         # Request models
│       └── response.py        # Response models
│
├── services/
│   ├── __init__.py
│   ├── asr_service.py         # ASR service (enhanced)
│   ├── translation_service.py # Translation service wrapper
│   ├── tts_service.py         # TTS service (enhanced)
│   └── audio_processor.py     # Audio processing utilities
│
├── utils/
│   ├── __init__.py
│   ├── language_mapper.py    # ISO to NLLB lang_script mappings
│   ├── voice_mapper.py       # Cartesia voice ID mappings
│   ├── config.py             # Configuration loader
│   └── logger.py             # Logging setup
│
├── models/                    # Model files (if storing locally)
│   └── .gitkeep
│
├── cache/                     # Local cache (if not using Redis)
│   └── .gitkeep
│
├── tests/
│   ├── __init__.py
│   ├── test_asr.py
│   ├── test_translation.py
│   ├── test_tts.py
│   ├── test_api.py
│   └── fixtures/
│       └── test_audio.wav
│
├── config.yaml               # Configuration file
├── requirements.txt          # Python dependencies
├── Dockerfile
├── docker-compose.yml
├── .env.example             # Example environment variables
├── README.md
└── API_DESIGN_PLAN.md      # This document
```

---

## 15. Implementation Phases

### Phase 1: MVP (Week 1-2)
- ✅ Basic API endpoint (FastAPI)
- ✅ Integrate ASR service
- ✅ Integrate translation service
- ✅ Integrate TTS service
- ✅ Basic error handling
- ✅ Simple streaming response
- ✅ Local testing

### Phase 2: Enhancement (Week 3)
- ✅ Language code mapping utilities
- ✅ Audio preprocessing
- ✅ Improved error handling
- ✅ Request validation
- ✅ Logging and monitoring
- ✅ Health checks

### Phase 3: Optimization (Week 4)
- ✅ Caching (Redis)
- ✅ Rate limiting
- ✅ Performance optimization
- ✅ Load testing
- ✅ Documentation

### Phase 4: Production Ready (Week 5+)
- ✅ Authentication/Authorization
- ✅ Docker containerization
- ✅ Deployment scripts
- ✅ Monitoring dashboards
- ✅ Comprehensive testing

---

## 16. Dependencies

### Core Dependencies
```txt
fastapi>=0.104.0
uvicorn[standard]>=0.24.0
python-multipart>=0.0.6
pydantic>=2.0.0
```

### ML/AI Dependencies
```txt
faster-whisper>=0.10.0
ctranslate2>=3.20.0
transformers>=4.35.0
torch>=2.0.0
```

### Audio Processing
```txt
librosa>=0.10.0
soundfile>=0.12.0
pydub>=0.25.0
numpy>=1.24.0
```

### HTTP Client (for Cartesia API)
```txt
httpx>=0.25.0  # Async HTTP client for Cartesia SSE
# or
aiohttp>=3.9.0  # Alternative async HTTP client
```

### Optional (for scalability)
```txt
redis>=5.0.0
celery>=5.3.0
```

---

## 17. Voice Mapping Strategy

### 17.1 Cartesia Voice ID Mapping

The system maintains an internal mapping of target languages to Cartesia voice configurations. This mapping is **NOT exposed** in the API request parameters. The voice selection is automatic based on the `target_lang` ISO code provided.

**Voice Mapping Structure** (`utils/voice_mapper.py`):

```python
CARTESIA_VOICE_CONFIG = {
    # Format: ISO_code -> {voice_id, model_id, emotion, speed, volume, description}
    "ja": {
        "voice_id": "59d4fd2f-f5eb-4410-8105-58db7661144f",
        "model_id": "sonic-english",  # or appropriate model for Japanese
        "emotion": "calm",
        "speed": 1.0,
        "volume": 1.0,
        "description": "Yuki Japanese Female Calm"
    },
    "en": {
        "voice_id": "<default_english_voice_id>",
        "model_id": "sonic-english",
        "emotion": "neutral",
        "speed": 1.0,
        "volume": 1.0,
        "description": "English Neutral Voice"
    },
    "hi": {
        "voice_id": "<default_hindi_voice_id>",
        "model_id": "sonic-english",  # or appropriate model
        "emotion": "neutral",
        "speed": 1.0,
        "volume": 1.0,
        "description": "Hindi Neutral Voice"
    },
    "ko": {
        "voice_id": "<default_korean_voice_id>",
        "model_id": "sonic-english",  # or appropriate model
        "emotion": "neutral",
        "speed": 1.0,
        "volume": 1.0,
        "description": "Korean Neutral Voice"
    },
    # Add more language mappings as needed
    # ... complete mapping for all supported languages
}

def get_voice_config(target_lang_iso: str) -> Dict:
    """
    Get Cartesia voice configuration for target language.
    
    Args:
        target_lang_iso: ISO language code (e.g., "ja", "en", "hi")
    
    Returns:
        Dictionary with voice_id, model_id, emotion, speed, volume
    
    Raises:
        ValueError: If language not supported
    """
    target_lang_iso = target_lang_iso.lower().strip()
    if target_lang_iso not in CARTESIA_VOICE_CONFIG:
        # Fallback to English if language not found
        return CARTESIA_VOICE_CONFIG.get("en", {
            "voice_id": "<default_voice_id>",
            "model_id": "sonic-english",
            "emotion": "neutral",
            "speed": 1.0,
            "volume": 1.0,
            "description": "Default English Voice"
        })
    return CARTESIA_VOICE_CONFIG[target_lang_iso]
```

**Voice Selection Logic**:
1. Extract `target_lang` ISO code from request
2. Look up voice configuration in `CARTESIA_VOICE_CONFIG`
3. Use the voice_id, model_id, emotion, speed, and volume from the mapping
4. Fallback to English voice if target language not found in mapping

**Note**: Voice IDs and model IDs need to be obtained from Cartesia API and configured in the mapping. The example shows the structure - actual voice IDs need to be populated based on available Cartesia voices.

---

## 18. ISO to NLLB Lang_Script Mapping

### 17.1 Complete ISO to Lang_Script Mapping

The API accepts ISO 639-1/639-3 language codes (e.g., "ja", "en", "hi") and internally converts them to NLLB lang_script format (e.g., "jpn_Jpan", "eng_Latn", "hin_Deva").

**Complete Mapping Table** (`utils/language_mapper.py`):

```python
ISO_TO_NLLB = {
    # ISO code -> NLLB lang_script format
    "ace": "ace_Latn",  # Default to Latin script
    "acm": "acm_Arab",
    "acq": "acq_Arab",
    "aeb": "aeb_Arab",
    "afr": "afr_Latn",
    "ajp": "ajp_Arab",
    "aka": "aka_Latn",
    "amh": "amh_Ethi",
    "apc": "apc_Arab",
    "arb": "arb_Arab",
    "ar": "arb_Arab",  # ISO 639-1
    "ars": "ars_Arab",
    "ary": "ary_Arab",
    "arz": "arz_Arab",
    "asm": "asm_Beng",
    "ast": "ast_Latn",
    "awa": "awa_Deva",
    "ayr": "ayr_Latn",
    "azb": "azb_Arab",
    "azj": "azj_Latn",
    "bak": "bak_Cyrl",
    "bam": "bam_Latn",
    "ban": "ban_Latn",
    "bel": "bel_Cyrl",
    "bem": "bem_Latn",
    "ben": "ben_Beng",
    "bn": "ben_Beng",  # ISO 639-1
    "bho": "bho_Deva",
    "bjn": "bjn_Latn",  # Default to Latin
    "bod": "bod_Tibt",
    "bo": "bod_Tibt",  # ISO 639-1
    "bos": "bos_Latn",
    "bs": "bos_Latn",  # ISO 639-1
    "bug": "bug_Latn",
    "bul": "bul_Cyrl",
    "bg": "bul_Cyrl",  # ISO 639-1
    "cat": "cat_Latn",
    "ca": "cat_Latn",  # ISO 639-1
    "ceb": "ceb_Latn",
    "ces": "ces_Latn",
    "cs": "ces_Latn",  # ISO 639-1
    "cjk": "cjk_Latn",
    "ckb": "ckb_Arab",
    "crh": "crh_Latn",
    "cym": "cym_Latn",
    "cy": "cym_Latn",  # ISO 639-1
    "dan": "dan_Latn",
    "da": "dan_Latn",  # ISO 639-1
    "deu": "deu_Latn",
    "de": "deu_Latn",  # ISO 639-1
    "dik": "dik_Latn",
    "dyu": "dyu_Latn",
    "dzo": "dzo_Tibt",
    "dz": "dzo_Tibt",  # ISO 639-1
    "ell": "ell_Grek",
    "el": "ell_Grek",  # ISO 639-1
    "eng": "eng_Latn",
    "en": "eng_Latn",  # ISO 639-1
    "epo": "epo_Latn",
    "eo": "epo_Latn",  # ISO 639-1
    "est": "est_Latn",
    "et": "est_Latn",  # ISO 639-1
    "eus": "eus_Latn",
    "eu": "eus_Latn",  # ISO 639-1
    "ewe": "ewe_Latn",
    "ee": "ewe_Latn",  # ISO 639-1
    "fao": "fao_Latn",
    "fo": "fao_Latn",  # ISO 639-1
    "pes": "pes_Arab",  # Persian
    "fa": "pes_Arab",  # ISO 639-1
    "fij": "fij_Latn",
    "fj": "fij_Latn",  # ISO 639-1
    "fin": "fin_Latn",
    "fi": "fin_Latn",  # ISO 639-1
    "fon": "fon_Latn",
    "fra": "fra_Latn",
    "fr": "fra_Latn",  # ISO 639-1
    "fur": "fur_Latn",
    "fuv": "fuv_Latn",
    "gla": "gla_Latn",
    "gd": "gla_Latn",  # ISO 639-1
    "gle": "gle_Latn",
    "ga": "gle_Latn",  # ISO 639-1
    "glg": "glg_Latn",
    "gl": "glg_Latn",  # ISO 639-1
    "grn": "grn_Latn",
    "gn": "grn_Latn",  # ISO 639-1
    "guj": "guj_Gujr",
    "gu": "guj_Gujr",  # ISO 639-1
    "hat": "hat_Latn",
    "ht": "hat_Latn",  # ISO 639-1
    "hau": "hau_Latn",
    "ha": "hau_Latn",  # ISO 639-1
    "heb": "heb_Hebr",
    "he": "heb_Hebr",  # ISO 639-1
    "hin": "hin_Deva",
    "hi": "hin_Deva",  # ISO 639-1
    "hne": "hne_Deva",
    "hrv": "hrv_Latn",
    "hr": "hrv_Latn",  # ISO 639-1
    "hun": "hun_Latn",
    "hu": "hun_Latn",  # ISO 639-1
    "hye": "hye_Armn",
    "hy": "hye_Armn",  # ISO 639-1
    "ibo": "ibo_Latn",
    "ig": "ibo_Latn",  # ISO 639-1
    "ilo": "ilo_Latn",
    "ind": "ind_Latn",
    "id": "ind_Latn",  # ISO 639-1
    "isl": "isl_Latn",
    "is": "isl_Latn",  # ISO 639-1
    "ita": "ita_Latn",
    "it": "ita_Latn",  # ISO 639-1
    "jav": "jav_Latn",
    "jv": "jav_Latn",  # ISO 639-1
    "jpn": "jpn_Jpan",
    "ja": "jpn_Jpan",  # ISO 639-1
    "kab": "kab_Latn",
    "kac": "kac_Latn",
    "kam": "kam_Latn",
    "kan": "kan_Knda",
    "kn": "kan_Knda",  # ISO 639-1
    "kas": "kas_Deva",  # Default to Devanagari
    "kat": "kat_Geor",
    "ka": "kat_Geor",  # ISO 639-1
    "knc": "knc_Latn",  # Default to Latin
    "kaz": "kaz_Cyrl",
    "kk": "kaz_Cyrl",  # ISO 639-1
    "kbp": "kbp_Latn",
    "kea": "kea_Latn",
    "khm": "khm_Khmr",
    "km": "khm_Khmr",  # ISO 639-1
    "kik": "kik_Latn",
    "ki": "kik_Latn",  # ISO 639-1
    "kin": "kin_Latn",
    "rw": "kin_Latn",  # ISO 639-1
    "kir": "kir_Cyrl",
    "ky": "kir_Cyrl",  # ISO 639-1
    "kmb": "kmb_Latn",
    "kon": "kon_Latn",
    "kg": "kon_Latn",  # ISO 639-1
    "kor": "kor_Hang",
    "ko": "kor_Hang",  # ISO 639-1
    "kmr": "kmr_Latn",
    "lao": "lao_Laoo",
    "lo": "lao_Laoo",  # ISO 639-1
    "lvs": "lvs_Latn",
    "lv": "lvs_Latn",  # ISO 639-1
    "lij": "lij_Latn",
    "lim": "lim_Latn",
    "li": "lim_Latn",  # ISO 639-1
    "lin": "lin_Latn",
    "ln": "lin_Latn",  # ISO 639-1
    "lit": "lit_Latn",
    "lt": "lit_Latn",  # ISO 639-1
    "lmo": "lmo_Latn",
    "ltg": "ltg_Latn",
    "ltz": "ltz_Latn",
    "lb": "ltz_Latn",  # ISO 639-1
    "lua": "lua_Latn",
    "lug": "lug_Latn",
    "lg": "lug_Latn",  # ISO 639-1
    "luo": "luo_Latn",
    "lus": "lus_Latn",
    "mag": "mag_Deva",
    "mai": "mai_Deva",
    "mal": "mal_Mlym",
    "ml": "mal_Mlym",  # ISO 639-1
    "mar": "mar_Deva",
    "mr": "mar_Deva",  # ISO 639-1
    "min": "min_Latn",
    "mkd": "mkd_Cyrl",
    "mk": "mkd_Cyrl",  # ISO 639-1
    "plt": "plt_Latn",
    "mg": "plt_Latn",  # ISO 639-1
    "mlt": "mlt_Latn",
    "mt": "mlt_Latn",  # ISO 639-1
    "mni": "mni_Beng",
    "khk": "khk_Cyrl",  # Mongolian
    "mn": "khk_Cyrl",  # ISO 639-1
    "mos": "mos_Latn",
    "mri": "mri_Latn",
    "mi": "mri_Latn",  # ISO 639-1
    "zsm": "zsm_Latn",  # Malay
    "ms": "zsm_Latn",  # ISO 639-1
    "mya": "mya_Mymr",
    "my": "mya_Mymr",  # ISO 639-1
    "nld": "nld_Latn",
    "nl": "nld_Latn",  # ISO 639-1
    "nno": "nno_Latn",
    "nn": "nno_Latn",  # ISO 639-1
    "nob": "nob_Latn",
    "nb": "nob_Latn",  # ISO 639-1
    "npi": "npi_Deva",  # Nepali
    "ne": "npi_Deva",  # ISO 639-1
    "nso": "nso_Latn",
    "nus": "nus_Latn",
    "nya": "nya_Latn",
    "ny": "nya_Latn",  # ISO 639-1
    "oci": "oci_Latn",
    "oc": "oci_Latn",  # ISO 639-1
    "gaz": "gaz_Latn",  # Oromo
    "om": "gaz_Latn",  # ISO 639-1
    "ory": "ory_Orya",
    "or": "ory_Orya",  # ISO 639-1
    "pag": "pag_Latn",
    "pan": "pan_Guru",
    "pa": "pan_Guru",  # ISO 639-1
    "pap": "pap_Latn",
    "pol": "pol_Latn",
    "pl": "pol_Latn",  # ISO 639-1
    "por": "por_Latn",
    "pt": "por_Latn",  # ISO 639-1
    "prs": "prs_Arab",
    "pbt": "pbt_Arab",  # Pashto
    "ps": "pbt_Arab",  # ISO 639-1
    "quy": "quy_Latn",  # Quechua
    "qu": "quy_Latn",  # ISO 639-1
    "ron": "ron_Latn",
    "ro": "ron_Latn",  # ISO 639-1
    "run": "run_Latn",
    "rn": "run_Latn",  # ISO 639-1
    "rus": "rus_Cyrl",
    "ru": "rus_Cyrl",  # ISO 639-1
    "sag": "sag_Latn",
    "sg": "sag_Latn",  # ISO 639-1
    "san": "san_Deva",
    "sa": "san_Deva",  # ISO 639-1
    "sat": "sat_Beng",
    "scn": "scn_Latn",
    "shn": "shn_Mymr",
    "sin": "sin_Sinh",
    "si": "sin_Sinh",  # ISO 639-1
    "slk": "slk_Latn",
    "sk": "slk_Latn",  # ISO 639-1
    "slv": "slv_Latn",
    "sl": "slv_Latn",  # ISO 639-1
    "smo": "smo_Latn",
    "sm": "smo_Latn",  # ISO 639-1
    "sna": "sna_Latn",
    "sn": "sna_Latn",  # ISO 639-1
    "snd": "snd_Arab",
    "sd": "snd_Arab",  # ISO 639-1
    "som": "som_Latn",
    "so": "som_Latn",  # ISO 639-1
    "sot": "sot_Latn",
    "st": "sot_Latn",  # ISO 639-1
    "spa": "spa_Latn",
    "es": "spa_Latn",  # ISO 639-1
    "als": "als_Latn",  # Albanian
    "sq": "als_Latn",  # ISO 639-1
    "srd": "srd_Latn",
    "sc": "srd_Latn",  # ISO 639-1
    "srp": "srp_Cyrl",
    "sr": "srp_Cyrl",  # ISO 639-1
    "ssw": "ssw_Latn",
    "ss": "ssw_Latn",  # ISO 639-1
    "sun": "sun_Latn",
    "su": "sun_Latn",  # ISO 639-1
    "swe": "swe_Latn",
    "sv": "swe_Latn",  # ISO 639-1
    "swh": "swh_Latn",
    "sw": "swh_Latn",  # ISO 639-1
    "szl": "szl_Latn",
    "tam": "tam_Taml",
    "ta": "tam_Taml",  # ISO 639-1
    "tat": "tat_Cyrl",
    "tt": "tat_Cyrl",  # ISO 639-1
    "tel": "tel_Telu",
    "te": "tel_Telu",  # ISO 639-1
    "tgk": "tgk_Cyrl",
    "tg": "tgk_Cyrl",  # ISO 639-1
    "tgl": "tgl_Latn",
    "tl": "tgl_Latn",  # ISO 639-1
    "tha": "tha_Thai",
    "th": "tha_Thai",  # ISO 639-1
    "tir": "tir_Ethi",
    "ti": "tir_Ethi",  # ISO 639-1
    "taq": "taq_Latn",  # Default to Latin
    "tpi": "tpi_Latn",
    "tsn": "tsn_Latn",
    "tn": "tsn_Latn",  # ISO 639-1
    "tso": "tso_Latn",
    "ts": "tso_Latn",  # ISO 639-1
    "tuk": "tuk_Latn",
    "tk": "tuk_Latn",  # ISO 639-1
    "tum": "tum_Latn",
    "tur": "tur_Latn",
    "tr": "tur_Latn",  # ISO 639-1
    "twi": "twi_Latn",
    "tw": "twi_Latn",  # ISO 639-1
    "tzm": "tzm_Tfng",
    "uig": "uig_Arab",
    "ug": "uig_Arab",  # ISO 639-1
    "ukr": "ukr_Cyrl",
    "uk": "ukr_Cyrl",  # ISO 639-1
    "umb": "umb_Latn",
    "urd": "urd_Arab",
    "ur": "urd_Arab",  # ISO 639-1
    "uzn": "uzn_Latn",
    "uz": "uzn_Latn",  # ISO 639-1
    "vec": "vec_Latn",
    "vie": "vie_Latn",
    "vi": "vie_Latn",  # ISO 639-1
    "war": "war_Latn",
    "wol": "wol_Latn",
    "wo": "wol_Latn",  # ISO 639-1
    "xho": "xho_Latn",
    "xh": "xho_Latn",  # ISO 639-1
    "ydd": "ydd_Hebr",  # Yiddish
    "yi": "ydd_Hebr",  # ISO 639-1
    "yor": "yor_Latn",
    "yo": "yor_Latn",  # ISO 639-1
    "yue": "yue_Hant",  # Cantonese
    "zho": "zho_Hans",  # Chinese Simplified (default)
    "zh": "zho_Hans",  # ISO 639-1 (defaults to Simplified)
    "zul": "zul_Latn",
    "zu": "zul_Latn",  # ISO 639-1
}

# Helper function
def iso_to_nllb(iso_code: str) -> str:
    """
    Convert ISO 639-1/639-3 language code to NLLB lang_script format.
    
    Args:
        iso_code: ISO language code (e.g., "ja", "en", "hi")
    
    Returns:
        NLLB lang_script format (e.g., "jpn_Jpan", "eng_Latn", "hin_Deva")
    
    Raises:
        ValueError: If ISO code is not supported
    """
    iso_code = iso_code.lower().strip()
    if iso_code not in ISO_TO_NLLB:
        raise ValueError(f"Unsupported ISO language code: {iso_code}")
    return ISO_TO_NLLB[iso_code]
```

### 18.2 ISO to Cartesia Language Mapping

```python
ISO_TO_CARTESIA_LANG = {
    "en": "en",
    "fr": "fr",
    "de": "de",
    "es": "es",
    "pt": "pt",
    "zh": "zh",
    "ja": "ja",
    "hi": "hi",
    "it": "it",
    "ko": "ko",
    "nl": "nl",
    "pl": "pl",
    "ru": "ru",
    "sv": "sv",
    "tr": "tr",
    "tl": "tl",
    "bg": "bg",
    "ro": "ro",
    "ar": "ar",
    "cs": "cs",
    "el": "el",
    "fi": "fi",
    "hr": "hr",
    "ms": "ms",
    "sk": "sk",
    "da": "da",
    "ta": "ta",
    "uk": "uk",
    "hu": "hu",
    "no": "no",
    "vi": "vi",
    "bn": "bn",
    "th": "th",
    "he": "he",
    "ka": "ka",
    "id": "id",
    "te": "te",
    "gu": "gu",
    "kn": "kn",
    "ml": "ml",
    "mr": "mr",
    "pa": "pa",
}

def iso_to_cartesia(iso_code: str) -> str:
    """Convert ISO code to Cartesia language code."""
    iso_code = iso_code.lower().strip()
    return ISO_TO_CARTESIA_LANG.get(iso_code, "en")  # Default to English
```

### 18.3 Language Detection

- Use Whisper's language detection if source_lang not provided
- Map detected ISO language code to NLLB lang_script format using `iso_to_nllb()`
- Handle edge cases (dialects, regional variants)

---

## 19. Streaming Implementation Details

### 19.1 Cartesia SSE Streaming

The API uses Cartesia's Server-Sent Events (SSE) endpoint for TTS, which provides real-time audio streaming. The FastAPI endpoint proxies the SSE stream from Cartesia to the client.

**Implementation Approach**:
```python
async def stream_cartesia_tts(text: str, target_lang_iso: str):
    """
    Stream TTS audio from Cartesia SSE endpoint.
    
    Args:
        text: Translated text to convert to speech
        target_lang_iso: Target language ISO code
    
    Yields:
        Audio chunks (bytes) from Cartesia SSE stream
    """
    # Get voice configuration for target language
    voice_config = get_voice_config(target_lang_iso)
    cartesia_lang = iso_to_cartesia(target_lang_iso)
    
    # Prepare Cartesia API request
    payload = {
        "model_id": voice_config["model_id"],
        "transcript": text,
        "voice": {
            "mode": "id",
            "id": voice_config["voice_id"]
        },
        "output_format": {
            "container": "raw",
            "encoding": "pcm_f32le",
            "sample_rate": 24000
        },
        "generation_config": {
            "volume": voice_config["volume"],
            "speed": voice_config["speed"],
            "emotion": voice_config["emotion"]
        },
        "language": cartesia_lang
    }
    
    # Make async SSE request to Cartesia
    async with httpx.AsyncClient() as client:
        async with client.stream(
            "POST",
            "https://api.cartesia.ai/tts/sse",
            headers={
                "Authorization": f"Bearer {CARTESIA_API_KEY}",
                "Cartesia-Version": "2025-04-16",
                "Content-Type": "application/json"
            },
            json=payload
        ) as response:
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    # Parse SSE data
                    data = json.loads(line[6:])
                    if "audio" in data:
                        # Yield audio chunk
                        yield base64.b64decode(data["audio"])
```

**FastAPI Streaming Response**:
```python
return StreamingResponse(
    stream_cartesia_tts(translated_text, target_lang_iso),
    media_type="audio/pcm",  # or appropriate format
    headers={
        "X-Transcription": transcription,
        "X-Translation": translated_text,
        "X-Source-Language": source_lang_iso,
        "X-Target-Language": target_lang_iso,
        "X-Processing-Time": f"{processing_time_ms}"
    }
)
```

### 19.2 Streaming Headers

```
Content-Type: audio/pcm or audio/wav (depending on Cartesia output format)
Transfer-Encoding: chunked
X-Transcription: <transcribed_text>
X-Translation: <translated_text>
X-Source-Language: <source_lang_iso_code>
X-Target-Language: <target_lang_iso_code>
X-Processing-Time: <total_time_ms>
```

### 19.3 Error Handling in SSE Stream

- Handle Cartesia API errors gracefully
- Parse SSE error events from Cartesia
- Return appropriate HTTP error codes
- Log errors for debugging

---

## 20. Future Enhancements

### 20.1 Short-term
- WebSocket support for real-time streaming
- Batch processing endpoint
- Audio format conversion options
- Voice selection UI/API

### 20.2 Long-term
- Multi-language support (translate to multiple languages)
- Audio quality enhancement
- Custom voice training integration
- Analytics dashboard
- A/B testing for model versions

---

## 21. Risk Assessment & Mitigation

### 21.1 Technical Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| Model loading failures | High | Health checks, graceful degradation |
| GPU memory exhaustion | High | Request queuing, model quantization |
| Cartesia API limits | Medium | Caching, rate limiting, fallback, retry logic |
| Audio format incompatibility | Low | Comprehensive validation, conversion |
| Language code mismatches | Medium | Comprehensive mapping tables, validation |

### 21.2 Operational Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| High latency | High | Caching, optimization, async processing |
| Cost overruns (Cartesia API) | Medium | Usage monitoring, caching, rate limiting |
| Model updates breaking changes | Medium | Versioning, testing, gradual rollout |

---

## 22. Success Metrics

### 22.1 Performance Metrics
- **Latency**: < 4 seconds for 30-second audio (p95)
- **Throughput**: > 10 requests/second per instance
- **Error Rate**: < 1%
- **Uptime**: > 99.5%

### 22.2 Quality Metrics
- Transcription accuracy (WER)
- Translation quality (BLEU score, human evaluation)
- TTS naturalness (MOS score)

### 22.3 Business Metrics
- API usage (requests per day)
- User satisfaction
- Cost per request

---

## Conclusion

This plan provides a comprehensive, scalable foundation for building the audio translation API. The architecture is designed to be:

- **Modular**: Each component is independent and testable
- **Scalable**: Can handle increased load through horizontal scaling
- **Maintainable**: Clear separation of concerns, good documentation
- **Extensible**: Easy to add new features (caching, async processing, etc.)

The phased implementation approach allows for iterative development and testing, ensuring a robust production-ready system.

---

## Next Steps

1. **Review and Approve Plan**: Stakeholder review
2. **Set Up Development Environment**: Install dependencies, configure models
3. **Implement Phase 1 (MVP)**: Core functionality
4. **Test and Iterate**: Based on feedback
5. **Deploy and Monitor**: Production deployment with monitoring

---

**Document Version**: 1.0  
**Last Updated**: 2024-01-01  
**Author**: AI Assistant  
**Status**: Draft - Ready for Review

