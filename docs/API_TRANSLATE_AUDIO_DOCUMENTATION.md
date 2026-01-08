# API Documentation: `/api/v1/translate-audio`

## Overview

The `/api/v1/translate-audio` endpoint provides end-to-end audio translation with real-time Server-Sent Events (SSE) streaming. It processes audio through a complete ASR → Translation → TTS pipeline, delivering progressive updates as each stage completes.

**Base URL:** `https://rakuten-d1.shunyalabs.ai/`

**Full Endpoint:** `https://rakuten-d1.shunyalabs.ai/api/v1/translate-audio`

---

## Key Features

- ✅ **Progressive SSE Streaming** - Receive results as each stage completes (5x faster feedback)
- ✅ **Multi-language Support** - 200+ languages via NLLB-200 translation model
- ✅ **Gender-Specific Voices** - Choose male or female TTS voices
- ✅ **Real-time Audio Streaming** - Audio chunks delivered progressively
- ✅ **Session Management** - Track conversations with session IDs
- ✅ **Memory Optimized** - Efficient processing with automatic cleanup

---

## HTTP Method

```
POST /api/v1/translate-audio
```

---

## Request Format

### Content Type
```
multipart/form-data
```

### Parameters

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `audio` | File | **Yes** | - | Audio file to translate. Supported formats: `wav`, `mp3`, `m4a`, `flac`, `webm`, `ogg` |
| `source_lang` | String | **Yes** | - | Source language ISO 639-1/639-3 code (e.g., `ja`, `en`, `hi`) |
| `target_lang` | String | **Yes** | - | Target language ISO 639-1/639-3 code (e.g., `ja`, `en`, `hi`) |
| `speaker_gender` | String | No | `female` | TTS voice gender: `male` or `female` |
| `speaker` | String | No | `client` | Speaker type: `agent` or `client` (for session tracking) |
| `stream` | Boolean | No | `true` | Enable SSE streaming response |
| `session_id` | String | No | `null` | Session ID for conversation tracking |
| `agent_name` | String | No | `null` | Agent name (for session initialization) |
| `client_name` | String | No | `null` | Client name (for session initialization) |

### Parameter Details

#### `audio` (File)
- **Format:** Binary file upload
- **Supported Formats:** WAV, MP3, M4A, FLAC, WebM, OGG
- **Max Duration:** 300 seconds (5 minutes) - configurable
- **Max File Size:** 50 MB
- **Sample Rate:** Automatically resampled to 16 kHz for ASR

#### `source_lang` & `target_lang` (String)
- **Format:** ISO 639-1 (2-letter) or ISO 639-3 (3-letter) language codes
- **Examples:**
  - English: `en`
  - Japanese: `ja`
  - Hindi: `hi`
  - Spanish: `es`
  - French: `fr`
  - German: `de`
  - Chinese: `zh`
  - Korean: `ko`
  - Portuguese: `pt`
  - Italian: `it`
  - Russian: `ru`
  - Arabic: `ar`
  - And 180+ more languages

#### `speaker_gender` (String)
- **Values:** `male` or `female`
- **Default:** `female`
- **Purpose:** Selects gender-specific TTS voice for the target language
- **Voice Quality:** Language-specific native voices via Cartesia AI

#### `speaker` (String)
- **Values:** `agent` or `client`
- **Default:** `client`
- **Purpose:** Identifies the speaker in a conversation session
- **Usage:** Used with `session_id` for tracking multi-turn conversations

#### `stream` (Boolean)
- **Values:** `true` or `false`
- **Default:** `true`
- **Purpose:** Enable progressive SSE streaming vs. complete response

#### `session_id` (String)
- **Format:** Unique identifier string
- **Purpose:** Track multi-turn conversations
- **Behavior:** 
  - If session doesn't exist, creates new session
  - Stores transcriptions and translations for analytics
  - Language settings locked on first request

---

## Response Format

### Streaming Response (stream=true)

**Content-Type:** `text/event-stream`

The endpoint returns Server-Sent Events (SSE) with progressive updates:

#### Event Flow

```
1. processing_start → Pipeline started
2. transcription     → ASR complete (~1s)
3. translation       → Translation ready (~1.2s)
4. audio chunks      → TTS streaming (1.2-5s)
5. done             → Complete with summary
```

#### SSE Event Types

##### 1. Processing Start Event
```
event: processing_start
data: {"status": "processing", "stage": "started", "request_id": "uuid"}
```

**Fields:**
- `status`: Always `"processing"`
- `stage`: Always `"started"`
- `request_id`: Unique UUID for this request

---

##### 2. Transcription Event
```
event: transcription
data: {
  "transcription": "私は朝は卵豆腐とサラダを食べます。",
  "detected_language": "ja",
  "source_language": "ja",
  "processing_time_ms": 984.5
}
```

**Fields:**
- `transcription` (string): Original transcribed text from audio
- `detected_language` (string): Language detected by ASR model
- `source_language` (string): Source language provided in request
- `processing_time_ms` (float): ASR processing time in milliseconds

---

##### 3. Translation Event
```
event: translation
data: {
  "translation": "I eat egg tofu and salad in the morning.",
  "source_language": "ja",
  "target_language": "en",
  "speaker_gender": "female",
  "processing_time_ms": 144.2
}
```

**Fields:**
- `translation` (string): Translated text
- `source_language` (string): Source language ISO code
- `target_language` (string): Target language ISO code
- `speaker_gender` (string): Voice gender used for TTS
- `processing_time_ms` (float): Translation processing time in milliseconds

---

##### 4. Audio Chunk Events (Multiple)
```
data: <base64_encoded_audio_chunk>
```

**Format:**
- **Encoding:** Base64-encoded binary audio
- **Audio Format:** PCM (raw audio)
- **Sample Rate:** 24 kHz
- **Encoding:** PCM Float32 Little Endian (`pcm_f32le`)
- **Chunk Size:** Variable (streaming from Cartesia)
- **Count:** Multiple chunks per response (typically 10-30)

**Example:**
```
data: UklGRiQAAABXQVZFZm10IBAAAAABAAEAQB8AAAB9AAACAA...
```

---

##### 5. Done Event
```
event: done
data: {
  "status": "complete",
  "total_audio_chunks": 17,
  "total_audio_bytes": 213992,
  "processing_times": {
    "asr_ms": 984.5,
    "translation_ms": 144.2
  }
}
```

**Fields:**
- `status` (string): Always `"complete"`
- `total_audio_chunks` (int): Number of audio chunks sent
- `total_audio_bytes` (int): Total bytes of audio data
- `processing_times` (object): Timing breakdown
  - `asr_ms` (float): ASR processing time
  - `translation_ms` (float): Translation processing time

---

##### 6. Error Event (On Failure)
```
event: error
data: {
  "status": "error",
  "error": "Source language 'xyz' not supported by ASR model",
  "error_type": "ValueError"
}
```

**Fields:**
- `status` (string): Always `"error"`
- `error` (string): Human-readable error message
- `error_type` (string): Python exception type

---

### Non-Streaming Response (stream=false)

**Content-Type:** `audio/pcm`

Returns complete audio file with metadata in HTTP headers.

#### Response Headers

| Header | Description | Encoding |
|--------|-------------|----------|
| `Content-Type` | Always `audio/pcm` | - |
| `Content-Disposition` | Filename: `translated_audio.pcm` | - |
| `X-Transcription` | Original transcribed text | Base64 |
| `X-Translation` | Translated text | Base64 |
| `X-Source-Language` | Source language ISO code | Plain text |
| `X-Target-Language` | Target language ISO code | Plain text |
| `X-Speaker-Gender` | Voice gender used | Plain text |
| `X-Processing-Time` | Total processing time in ms | Plain text |
| `X-Transcription-Encoding` | Always `base64` | - |
| `X-Translation-Encoding` | Always `base64` | - |
| `X-Request-ID` | Unique request identifier | Plain text |

#### Response Body
- **Format:** Raw PCM audio (Float32 LE)
- **Sample Rate:** 24 kHz
- **Channels:** Mono

---

## Example Requests

### cURL Example (Streaming)

```bash
curl -X POST "https://rakuten-d1.shunyalabs.ai/api/v1/translate-audio" \
  -H "Accept: text/event-stream" \
  -F "audio=@/path/to/audio.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "speaker_gender=female" \
  -F "stream=true"
```

### cURL Example (Non-Streaming)

```bash
curl -X POST "https://rakuten-d1.shunyalabs.ai/api/v1/translate-audio" \
  -F "audio=@/path/to/audio.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "speaker_gender=male" \
  -F "stream=false" \
  --output translated_audio.pcm
```

### Python Example (Streaming with SSE)

```python
import requests
import base64
import json

url = "https://rakuten-d1.shunyalabs.ai/api/v1/translate-audio"

files = {
    'audio': open('audio.wav', 'rb')
}

data = {
    'source_lang': 'ja',
    'target_lang': 'en',
    'speaker_gender': 'female',
    'stream': 'true'
}

# Stream SSE events
response = requests.post(url, files=files, data=data, stream=True)

audio_chunks = []
transcription = None
translation = None

for line in response.iter_lines():
    if line:
        line = line.decode('utf-8')
        
        if line.startswith('event:'):
            event_type = line.split(':', 1)[1].strip()
        elif line.startswith('data:'):
            data_content = line.split(':', 1)[1].strip()
            
            if event_type == 'processing_start':
                event_data = json.loads(data_content)
                print(f"Processing started: {event_data['request_id']}")
                
            elif event_type == 'transcription':
                event_data = json.loads(data_content)
                transcription = event_data['transcription']
                print(f"Transcription: {transcription}")
                
            elif event_type == 'translation':
                event_data = json.loads(data_content)
                translation = event_data['translation']
                print(f"Translation: {translation}")
                
            elif event_type == 'done':
                event_data = json.loads(data_content)
                print(f"Complete! Chunks: {event_data['total_audio_chunks']}")
                
            else:
                # Audio chunk
                audio_data = base64.b64decode(data_content)
                audio_chunks.append(audio_data)

# Combine audio chunks
complete_audio = b''.join(audio_chunks)

# Save to file
with open('output.pcm', 'wb') as f:
    f.write(complete_audio)
```

### JavaScript Example (Browser)

```javascript
const formData = new FormData();
formData.append('audio', audioFile);
formData.append('source_lang', 'ja');
formData.append('target_lang', 'en');
formData.append('speaker_gender', 'female');
formData.append('stream', 'true');

const response = await fetch('https://rakuten-d1.shunyalabs.ai/api/v1/translate-audio', {
  method: 'POST',
  body: formData
});

const reader = response.body.getReader();
const decoder = new TextDecoder();
let buffer = '';

const audioChunks = [];
let transcription = null;
let translation = null;

while (true) {
  const { done, value } = await reader.read();
  if (done) break;
  
  buffer += decoder.decode(value, { stream: true });
  const lines = buffer.split('\n');
  buffer = lines.pop(); // Keep incomplete line
  
  let eventType = null;
  
  for (const line of lines) {
    if (line.startsWith('event:')) {
      eventType = line.substring(6).trim();
    } else if (line.startsWith('data:')) {
      const data = line.substring(5).trim();
      
      if (eventType === 'processing_start') {
        const event = JSON.parse(data);
        console.log('Processing started:', event.request_id);
        
      } else if (eventType === 'transcription') {
        const event = JSON.parse(data);
        transcription = event.transcription;
        console.log('Transcription:', transcription);
        
      } else if (eventType === 'translation') {
        const event = JSON.parse(data);
        translation = event.translation;
        console.log('Translation:', translation);
        
      } else if (eventType === 'done') {
        const event = JSON.parse(data);
        console.log('Complete! Chunks:', event.total_audio_chunks);
        
      } else {
        // Audio chunk (base64)
        const audioData = Uint8Array.from(atob(data), c => c.charCodeAt(0));
        audioChunks.push(audioData);
      }
      
      eventType = null;
    }
  }
}

// Play audio or process further
const audioBlob = new Blob(audioChunks, { type: 'audio/pcm' });
```

---

## Audio Processing Pipeline

### 1. Audio Preprocessing
- **Validation:** Checks file format, duration, and size
- **Conversion:** Converts to 16 kHz mono WAV for ASR
- **Supported Input Formats:** WAV, MP3, M4A, FLAC, WebM, OGG

### 2. Automatic Speech Recognition (ASR)
- **Model:** Faster Whisper (CTranslate2 optimized)
- **Engine:** Custom Medasr-v3 model + Hindi-specific model
- **Device:** CUDA GPU (with CPU fallback)
- **Precision:** INT8 + Float16 mixed precision
- **Languages:** 99 languages supported
- **Output:** Transcribed text + detected language

### 3. Translation
- **Model:** NLLB-200 (1.3B parameters, INT8 quantized)
- **Engine:** CTranslate2 for fast inference
- **Languages:** 200+ language pairs
- **Device:** CUDA GPU (with CPU fallback)
- **Output:** Translated text in target language

### 4. Text-to-Speech (TTS)
- **Service:** Cartesia AI Sonic 3
- **Streaming:** Real-time SSE streaming
- **Voices:** 40+ languages with male/female options
- **Output Format:** PCM Float32 LE, 24 kHz
- **Chunk Size:** Variable (streaming)

---

## Supported Languages

### Tier 1 Languages (Dedicated TTS Voices)

#### With Male & Female Voices:
- **English** (`en`)
- **Spanish** (`es`)
- **French** (`fr`)
- **German** (`de`)
- **Italian** (`it`)
- **Portuguese** (`pt`)
- **Russian** (`ru`)
- **Chinese** (`zh`)
- **Japanese** (`ja`)
- **Korean** (`ko`)
- **Hindi** (`hi`)
- **Arabic** (`ar`)
- **Turkish** (`tr`)
- **Polish** (`pl`)
- **Dutch** (`nl`)
- **Swedish** (`sv`)
- **Indonesian** (`id`)
- **Vietnamese** (`vi`)
- **Thai** (`th`)
- **Hebrew** (`he`)
- **Ukrainian** (`uk`)
- **Greek** (`el`)
- **Czech** (`cs`)
- **Romanian** (`ro`)
- **Danish** (`da`)
- **Hungarian** (`hu`)
- **Norwegian** (`no`)
- **Finnish** (`fi`)
- **Bengali** (`bn`)
- **Tamil** (`ta`)
- **Telugu** (`te`)
- **Gujarati** (`gu`)
- **Kannada** (`kn`)
- **Malayalam** (`ml`)
- **Marathi** (`mr`)
- **Punjabi** (`pa`)
- **Croatian** (`hr`)
- **Slovak** (`sk`)
- **Bulgarian** (`bg`)
- **Tagalog** (`tl`)
- **Georgian** (`ka`)
- **Malay** (`ms`)

### Additional Languages (ASR & Translation Only)

The API supports 200+ languages for ASR and translation. If a dedicated TTS voice isn't available for the target language, the system falls back to an English voice with best-effort synthesis. See the [Language Mapper](/utils/language_mapper.py) for the complete list.

---

## Voice Configuration

Each language has gender-specific voice IDs configured in the system:

### Example Voice Configurations

#### Japanese (`ja`)
- **Female:** Yuki (voice_id: `59d4fd2f-f5eb-4410-8105-58db7661144f`)
- **Male:** Kenji (voice_id: `6b92f628-be90-497c-8f4c-3b035002df71`)

#### English (`en`)
- **Female:** Tessa (voice_id: `6ccbfb76-1fc6-48f7-b71d-91ac6298247b`)
- **Male:** Kiefer (voice_id: `228fca29-3a0a-435c-8728-5cb483251068`)

#### Hindi (`hi`)
- **Female:** Riya (voice_id: `faf0731e-dfb9-4cfc-8119-259a79b27e12`)
- **Male:** Neeraj (voice_id: `9b953e7b-86a8-42f0-b625-1434fb15392b`)

For the complete voice mapping, see [Voice Mapper](/utils/voice_mapper.py).

---

## Error Responses

### HTTP Status Codes

| Status Code | Description |
|-------------|-------------|
| `200` | Success - streaming response |
| `400` | Bad Request - invalid parameters |
| `413` | Payload Too Large - file exceeds size limit |
| `422` | Unprocessable Entity - invalid audio format |
| `500` | Internal Server Error - processing failure |

### Error Response Format

```json
{
  "detail": "Source language 'xyz' not supported by ASR model"
}
```

### Common Errors

#### 1. Unsupported Language
```json
{
  "detail": "Source language 'xyz' not supported by ASR model"
}
```
**Cause:** Source language not supported by Whisper
**Solution:** Use a supported language code

#### 2. Invalid Speaker Gender
```json
{
  "detail": "Invalid speaker_gender 'other'. Must be 'male' or 'female'."
}
```
**Cause:** Invalid `speaker_gender` parameter
**Solution:** Use `male` or `female`

#### 3. Audio Too Long
```json
{
  "detail": "Audio duration exceeds maximum allowed (300 seconds)"
}
```
**Cause:** Audio file exceeds max duration
**Solution:** Split audio into shorter segments

#### 4. Invalid Audio Format
```json
{
  "detail": "Unsupported audio format"
}
```
**Cause:** Audio format not recognized
**Solution:** Convert to WAV, MP3, M4A, FLAC, WebM, or OGG

---

## Performance Metrics

### Typical Processing Times (5-second audio)

| Stage | Time | Description |
|-------|------|-------------|
| Audio Loading | 0.1s | File upload & validation |
| ASR | 1.0s | Speech-to-text |
| Translation | 0.2s | Text translation |
| TTS | 3-4s | Text-to-speech streaming |
| **Total** | **~5s** | End-to-end |

### Progressive Advantage

- **Traditional Flow:** Wait 5 seconds → See everything
- **Progressive SSE:** See transcription in 1 second! ⚡

Users receive transcription and translation **5x faster** than waiting for complete audio.

---

## Rate Limiting

**Current Status:** Not enabled

**Recommended:** 60 requests per minute per IP (configurable in `config.yaml`)

---

## Session Management

The endpoint supports session tracking for multi-turn conversations:

### Creating a Session

```bash
curl -X POST "https://rakuten-d1.shunyalabs.ai/api/v1/translate-audio" \
  -F "audio=@audio.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "session_id=session-12345" \
  -F "speaker=agent" \
  -F "agent_name=John Doe" \
  -F "client_name=Tanaka San"
```

### Session Behavior

- **First Request:** Creates session with language settings from agent's perspective
- **Subsequent Requests:** Reuses existing session and stores transcriptions
- **Language Locking:** Source/target languages set on first request
- **Transcription Storage:** All conversations stored for analytics

### Session Analytics

Use the session management API to retrieve conversation history:
- GET `/api/v1/sessions/{session_id}` - Get session details
- GET `/api/v1/sessions/{session_id}/transcriptions` - Get conversation history

---

## Best Practices

### 1. Audio Quality
- **Sample Rate:** 16 kHz or higher (automatically resampled)
- **Format:** WAV for best compatibility
- **Duration:** Keep under 60 seconds for faster processing
- **Noise:** Clean audio produces better transcription

### 2. Language Selection
- **Auto-Detection:** ASR detects language, but providing correct `source_lang` improves accuracy
- **Consistency:** Use consistent language codes (prefer 2-letter ISO codes)

### 3. Streaming Optimization
- **Always use `stream=true`** for better UX (5x faster feedback)
- **Handle progressive updates** in your client
- **Parse SSE events properly** to distinguish metadata from audio

### 4. Error Handling
- **Validate language codes** before sending requests
- **Check audio format** client-side
- **Implement retry logic** for network errors
- **Handle SSE disconnections** gracefully

### 5. Audio Decoding
- **Format:** PCM Float32 LE, 24 kHz, Mono
- **Decoding:** Base64 decode → binary PCM
- **Playback:** Convert to WAV or use Web Audio API

---

## Advanced Usage

### Converting PCM to WAV (Python)

```python
import wave
import struct

def pcm_to_wav(pcm_data, output_path, sample_rate=24000):
    """Convert PCM Float32 LE to WAV file"""
    # Convert bytes to float32 array
    num_samples = len(pcm_data) // 4
    float_samples = struct.unpack(f'<{num_samples}f', pcm_data)
    
    # Convert float32 (-1.0 to 1.0) to int16
    int_samples = [int(sample * 32767) for sample in float_samples]
    
    # Write WAV file
    with wave.open(output_path, 'wb') as wav_file:
        wav_file.setnchannels(1)  # Mono
        wav_file.setsampwidth(2)  # 2 bytes per sample (int16)
        wav_file.setframerate(sample_rate)
        
        for sample in int_samples:
            wav_file.writeframes(struct.pack('<h', sample))

# Usage
with open('output.pcm', 'rb') as f:
    pcm_data = f.read()

pcm_to_wav(pcm_data, 'output.wav')
```

### Playing Audio in Browser (JavaScript)

```javascript
// Combine base64 audio chunks
const audioChunks = []; // From SSE stream

// Decode base64 to binary
const audioBuffers = audioChunks.map(chunk => {
  const binary = atob(chunk);
  const buffer = new Uint8Array(binary.length);
  for (let i = 0; i < binary.length; i++) {
    buffer[i] = binary.charCodeAt(i);
  }
  return buffer.buffer;
});

// Create AudioContext
const audioContext = new AudioContext();

// Decode PCM Float32 LE
const combinedBuffer = new Float32Array(
  audioBuffers.reduce((acc, buf) => [...acc, ...new Float32Array(buf)], [])
);

// Create AudioBuffer
const audioBuffer = audioContext.createBuffer(
  1, // mono
  combinedBuffer.length,
  24000 // sample rate
);

audioBuffer.getChannelData(0).set(combinedBuffer);

// Play audio
const source = audioContext.createBufferSource();
source.buffer = audioBuffer;
source.connect(audioContext.destination);
source.start(0);
```

---

## Interactive API Documentation

Explore the API interactively using Swagger UI:

**URL:** https://rakuten-d1.shunyalabs.ai/docs

Features:
- Try API endpoints directly from browser
- View request/response schemas
- Test different parameters
- Download responses

---

## Architecture & Technology Stack

### Backend
- **Framework:** FastAPI (Python)
- **ASGI Server:** Uvicorn
- **GPU Acceleration:** CUDA-enabled inference

### AI Models
- **ASR:** Faster Whisper (Medasr-v3-ct2, CTranslate2)
- **Translation:** NLLB-200 (1.3B INT8, CTranslate2)
- **TTS:** Cartesia AI Sonic 3 (cloud API)

### Infrastructure
- **Domain:** rakuten-d1.shunyalabs.ai
- **Protocol:** HTTPS
- **Streaming:** Server-Sent Events (SSE)

---

## Monitoring & Logging

All requests are logged with structured JSON logging:

```json
{
  "timestamp": "2025-01-05T10:30:15.123Z",
  "request_id": "uuid",
  "event": "request_received",
  "source_lang": "ja",
  "target_lang": "en",
  "speaker_gender": "female",
  "audio_filename": "audio.wav",
  "processing_time_ms": 5024.5
}
```

---

## Troubleshooting

### No Transcription Event

**Symptoms:** Streaming starts but no transcription event arrives

**Possible Causes:**
1. Audio file is empty or corrupted
2. Source language not supported
3. Audio quality too poor for ASR

**Solutions:**
- Verify audio file is valid
- Check source language is supported
- Test with high-quality audio sample

### No Audio Chunks

**Symptoms:** Transcription and translation work, but no audio chunks

**Possible Causes:**
1. Cartesia API key invalid
2. Network issues with Cartesia
3. Target language voice not configured

**Solutions:**
- Verify Cartesia API key in config
- Check Cartesia service status
- Use a supported target language

### High Latency

**Symptoms:** Processing takes longer than expected

**Possible Causes:**
1. Large audio file
2. GPU not available (CPU fallback)
3. High server load

**Solutions:**
- Use shorter audio clips
- Check GPU availability
- Consider load balancing

---

## Security Considerations

### Production Deployment

⚠️ **Important:** The current API has no authentication. For production:

1. **Add Authentication:** Implement API keys or OAuth
2. **Rate Limiting:** Enable rate limiting in config
3. **CORS:** Configure appropriate CORS origins
4. **HTTPS:** Always use HTTPS (already configured)
5. **Input Validation:** Validate all inputs server-side
6. **File Size Limits:** Enforce max file size (50 MB)

### Data Privacy

- Audio files are processed in-memory and not permanently stored
- Transcriptions stored only if `session_id` provided
- TTS synthesis uses Cartesia cloud service (external)

---

## Support & Resources

### Documentation
- [Main README](/README.md)
- [Progressive SSE Client Guide](/docs/PROGRESSIVE_SSE_CLIENT.md)
- [Testing Guide](/docs/TESTING_GUIDE.md)
- [SSE Format Specification](/docs/SSE_FORMAT.md)

### API Endpoints
- **Interactive Docs:** https://rakuten-d1.shunyalabs.ai/docs
- **Health Check:** https://rakuten-d1.shunyalabs.ai/health

### Testing
```bash
# Test with sample audio
curl -X POST "https://rakuten-d1.shunyalabs.ai/api/v1/translate-audio" \
  -F "audio=@sample.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "stream=true"
```

---

## Changelog

### Version 1.0.0 (Current)
- ✅ Progressive SSE streaming
- ✅ Gender-specific TTS voices
- ✅ 40+ languages with dedicated voices
- ✅ Session management
- ✅ Memory optimizations (60% reduction)
- ✅ WebM audio support
- ✅ Real-time audio streaming

---

## License

[Your License Here]

---

**Built with:** FastAPI • Faster Whisper • NLLB-200 • Cartesia AI

**Status:** ✅ Production Ready

**Last Updated:** January 5, 2026

