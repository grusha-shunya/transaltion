# API Integration Guide

**Complete guide for integrating the Audio Translation API into your application**

This guide provides everything you need to know to integrate the Audio Translation API into your application, including request/response formats, authentication, error handling, and code examples in multiple languages.

---

## Table of Contents

- [Getting Started](#getting-started)
- [Authentication](#authentication)
- [API Endpoints](#api-endpoints)
- [Request Format](#request-format)
- [Response Format](#response-format)
- [SSE Stream Format](#sse-stream-format)
- [Client Examples](#client-examples)
- [Error Handling](#error-handling)
- [Best Practices](#best-practices)
- [Rate Limiting](#rate-limiting)
- [Troubleshooting](#troubleshooting)

---

## Getting Started

### Base URL

```
http://your-server:8000
```

For local development:
```
http://localhost:8000
```

### API Version

Current API version: `v1`

All endpoints are prefixed with `/api/v1/`

### Quick Example

```bash
curl -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@input.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "speaker_gender=female" \
  -F "stream=true" \
  --output output.sse
```

---

## Authentication

Currently, the API does not require authentication for client requests. However, the API itself requires a Cartesia API key configured on the server side.

**Future versions may implement:**
- API key authentication
- JWT tokens
- OAuth 2.0

---

## API Endpoints

### 1. Health Check

Check API and service status.

**Endpoint:** `GET /health`

**Request:**
```bash
curl http://localhost:8000/health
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

**Response Fields:**
- `status` (string): Overall health status - `"healthy"` or `"degraded"`
- `services` (object): Status of each service
  - `asr` (string): ASR service status - `"ready"` or `"not_ready"`
  - `translation` (string): Translation service status
  - `tts` (string): TTS service status
- `models_loaded` (boolean): Whether all models are loaded
- `gpu_available` (boolean): Whether GPU is available

**Status Codes:**
- `200 OK` - API is healthy
- `503 Service Unavailable` - API is degraded or unavailable

---

### 2. Translate Audio

Translate audio from source language to target language.

**Endpoint:** `POST /api/v1/translate-audio`

**Content-Type:** `multipart/form-data`

**Request Parameters:**

| Parameter | Type | Required | Default | Description |
|-----------|------|----------|---------|-------------|
| `audio` | File | Yes | - | Audio file (wav, mp3, m4a, flac, webm, ogg) |
| `source_lang` | String | Yes | - | Source language ISO code (e.g., "ja", "en", "hi") |
| `target_lang` | String | Yes | - | Target language ISO code (e.g., "ja", "en", "hi") |
| `speaker_gender` | String | No | "female" | Voice gender - "male" or "female" |
| `stream` | Boolean | No | true | Enable streaming response |

**Supported Audio Formats:**
- WAV (.wav)
- MP3 (.mp3)
- M4A (.m4a)
- FLAC (.flac)
- WebM (.webm)
- OGG (.ogg)

**Audio Constraints:**
- Maximum duration: 300 seconds (5 minutes)
- Maximum file size: 50 MB
- Minimum duration: 0.1 seconds

**Language Codes:**

Common ISO 639-1 codes:
- `en` - English
- `ja` - Japanese
- `hi` - Hindi
- `es` - Spanish
- `fr` - French
- `de` - German
- `zh` - Chinese
- `ko` - Korean
- `pt` - Portuguese
- `ru` - Russian
- `ar` - Arabic
- `it` - Italian

See the main README for the complete list of 200+ supported languages.

**Response (Streaming Mode):**

When `stream=true` (default):

- **Content-Type:** `text/event-stream`
- **Body:** SSE formatted stream with base64-encoded audio chunks

**Response Headers:**

| Header | Description | Encoding |
|--------|-------------|----------|
| `X-Transcription` | Original transcribed text | Base64 |
| `X-Translation` | Translated text | Base64 |
| `X-Source-Language` | Source language ISO code | Plain text |
| `X-Target-Language` | Target language ISO code | Plain text |
| `X-Speaker-Gender` | Selected voice gender | Plain text |
| `X-Processing-Time` | Total processing time (ms) | Plain text |
| `X-Transcription-Encoding` | Header encoding type | "base64" |
| `X-Translation-Encoding` | Header encoding type | "base64" |

**Decoding Headers:**

```python
import base64

# Decode transcription
transcription_b64 = response.headers.get("X-Transcription")
transcription = base64.b64decode(transcription_b64).decode('utf-8')

# Decode translation
translation_b64 = response.headers.get("X-Translation")
translation = base64.b64decode(translation_b64).decode('utf-8')
```

```bash
# Using curl and command line
HEADER=$(curl -I http://... | grep X-Transcription | cut -d' ' -f2)
echo "$HEADER" | base64 -d
```

**Response (Non-Streaming Mode):**

When `stream=false`:

- **Content-Type:** `audio/pcm`
- **Body:** Raw PCM audio data
- **Headers:** Same as streaming mode
- **Content-Disposition:** `attachment; filename="translated_audio.pcm"`

**Audio Format (Output):**
- Format: PCM (raw audio)
- Encoding: 32-bit float little-endian (`pcm_f32le`)
- Sample Rate: 24,000 Hz
- Channels: 1 (mono)
- Byte Order: Little-endian

**Status Codes:**

- `200 OK` - Success
- `400 Bad Request` - Invalid parameters or audio format
- `500 Internal Server Error` - Server error

---

## Request Format

### Multipart Form Data

The API accepts `multipart/form-data` requests with the following structure:

```http
POST /api/v1/translate-audio HTTP/1.1
Host: localhost:8000
Content-Type: multipart/form-data; boundary=----WebKitFormBoundary7MA4YWxkTrZu0gW

------WebKitFormBoundary7MA4YWxkTrZu0gW
Content-Disposition: form-data; name="audio"; filename="input.wav"
Content-Type: audio/wav

[binary audio data]
------WebKitFormBoundary7MA4YWxkTrZu0gW
Content-Disposition: form-data; name="source_lang"

ja
------WebKitFormBoundary7MA4YWxkTrZu0gW
Content-Disposition: form-data; name="target_lang"

en
------WebKitFormBoundary7MA4YWxkTrZu0gW
Content-Disposition: form-data; name="speaker_gender"

female
------WebKitFormBoundary7MA4YWxkTrZu0gW
Content-Disposition: form-data; name="stream"

true
------WebKitFormBoundary7MA4YWxkTrZu0gW--
```

---

## Response Format

### Streaming Response (SSE)

The streaming response uses Server-Sent Events (SSE) format with progressive updates:

```
event: processing_start
data: {"status": "processing", "stage": "started", "request_id": "429d5968-1bc8-4f18-928b-79e8f8c1bc29"}

event: transcription
data: {"transcription": "私は朝は卵豆腐とサラダを食べます。", "detected_language": "ja", "source_language": "ja", "processing_time_ms": 939.62}

event: translation
data: {"translation": "I eat egg tofu and salad in the morning.", "source_language": "ja", "target_language": "en", "speaker_gender": "male", "processing_time_ms": 119.61}

data: UklGRgABAABXQVZFZm10IBAAAAABAAEAQB8AAAB9AAACABAAZGF0YQABAABdAN...

data: AAEAAAEAAAIAAAMAAAUAAAcAAAgAAAoAAAsAAA0AAA8AABEAABMAAAUABgYHCA...

data: BgYHCAkKCwsMDQ4PEBESExQVFhcYGRobHB0eHyAhIiMkJSYnKCkqKywtLi8w...

event: done
data: {"status": "complete", "total_audio_chunks": 17, "total_audio_bytes": 213992}
```

**Event Types (Progressive SSE):**

1. **processing_start event** (sent first):
```json
{
  "status": "processing",
  "stage": "started",
  "request_id": "unique-request-id"
}
```

2. **transcription event** (sent after ASR completes):
```json
{
  "transcription": "Original transcribed text",
  "detected_language": "ja",
  "source_language": "ja",
  "processing_time_ms": 939.62
}
```

3. **translation event** (sent after translation completes):
```json
{
  "translation": "Translated text",
  "source_language": "ja",
  "target_language": "en",
  "speaker_gender": "female",
  "processing_time_ms": 119.61
}
```

4. **data events** (sent multiple times for audio chunks):
- Format: `data: <base64_encoded_audio_chunk>\n\n`
- Each line contains a base64-encoded audio chunk
- No event name for audio chunks (default "message" type)

5. **done event** (sent once at end):
```json
{
  "status": "complete",
  "total_audio_chunks": 17,
  "total_audio_bytes": 213992
}
```

### Non-Streaming Response

When `stream=false`, the response is raw PCM audio:

```http
HTTP/1.1 200 OK
Content-Type: audio/pcm
Content-Disposition: attachment; filename="translated_audio.pcm"
X-Transcription: 44GT44KT44Gr44Gh44Gv
X-Translation: SGVsbG8=
X-Source-Language: ja
X-Target-Language: en
X-Speaker-Gender: female
X-Processing-Time: 2345.67

[raw PCM audio bytes]
```

---

## SSE Stream Format

### Parsing SSE in Different Languages

**JavaScript (Browser):**
```javascript
const eventSource = new EventSource('/api/v1/translate-audio?...');

// Processing start event
eventSource.addEventListener('processing_start', (event) => {
  const data = JSON.parse(event.data);
  console.log('Processing started:', data.request_id);
});

// Transcription event
eventSource.addEventListener('transcription', (event) => {
  const data = JSON.parse(event.data);
  console.log('Transcription:', data.transcription);
  console.log('Detected language:', data.detected_language);
  console.log('ASR time:', data.processing_time_ms + 'ms');
});

// Translation event
eventSource.addEventListener('translation', (event) => {
  const data = JSON.parse(event.data);
  console.log('Translation:', data.translation);
  console.log('Speaker gender:', data.speaker_gender);
  console.log('Translation time:', data.processing_time_ms + 'ms');
});

// Audio data (default message event)
eventSource.onmessage = (event) => {
  // Skip JSON data
  if (event.data.startsWith('{')) return;
  
  // Decode base64 audio
  const audioChunk = Uint8Array.from(atob(event.data), c => c.charCodeAt(0));
  // Process audio chunk...
};

// Done event
eventSource.addEventListener('done', (event) => {
  const summary = JSON.parse(event.data);
  console.log('Complete:', summary);
  eventSource.close();
});

// Error handling
eventSource.onerror = (error) => {
  console.error('SSE error:', error);
  eventSource.close();
};
```

**Python:**
```python
import httpx
import base64
import json

async def stream_translation():
    url = "http://localhost:8000/api/v1/translate-audio"
    
    files = {"audio": open("input.wav", "rb")}
    data = {
        "source_lang": "ja",
        "target_lang": "en",
        "speaker_gender": "female",
        "stream": True
    }
    
    async with httpx.AsyncClient(timeout=300.0) as client:
        async with client.stream("POST", url, files=files, data=data) as response:
            audio_chunks = []
            
            current_event = None
            async for line in response.aiter_lines():
                line = line.strip()
                
                # Parse event type
                if line.startswith("event: "):
                    current_event = line[7:]
                    continue
                
                # Parse data
                if line.startswith("data: "):
                    data_content = line[6:]
                    
                    # Handle different event types
                    if current_event == "processing_start":
                        event_data = json.loads(data_content)
                        print(f"Processing started: {event_data['request_id']}")
                    elif current_event == "transcription":
                        event_data = json.loads(data_content)
                        print(f"Transcription: {event_data['transcription']}")
                        print(f"ASR time: {event_data['processing_time_ms']:.0f}ms")
                    elif current_event == "translation":
                        event_data = json.loads(data_content)
                        print(f"Translation: {event_data['translation']}")
                        print(f"Translation time: {event_data['processing_time_ms']:.0f}ms")
                    elif current_event == "done":
                        event_data = json.loads(data_content)
                        print(f"Stream complete: {event_data}")
                    else:
                        # Audio chunk (no event name)
                        if not data_content.startswith("{"):
                            audio_chunk = base64.b64decode(data_content)
                            audio_chunks.append(audio_chunk)
            
            # Save complete audio
            audio_bytes = b''.join(audio_chunks)
            with open("output.pcm", "wb") as f:
                f.write(audio_bytes)
            
            return audio_bytes
```

**Using the Provided Decoder:**
```bash
# Save SSE stream to file
curl -N -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@input.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  --output output.sse

# Decode to PCM
python sse_client_decoder.py --file output.sse --output audio.pcm

# Or pipe directly
curl -N -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@input.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  | python sse_client_decoder.py --stdin --output audio.pcm
```

---

## Client Examples

### cURL

**Streaming mode (save SSE):**
```bash
curl -N -X POST "http://localhost:8000/api/v1/translate-audio" \
  -H "accept: text/event-stream" \
  -F "audio=@japanese_audio.wav;type=audio/wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "speaker_gender=female" \
  -F "stream=true" \
  --output output.sse
```

**Non-streaming mode (save PCM):**
```bash
curl -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@input.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "speaker_gender=male" \
  -F "stream=false" \
  --output output.pcm
```

**Get metadata from headers:**
```bash
curl -i -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@input.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "stream=false" \
  --output output.pcm 2>&1 | grep "X-Transcription"
```

---

### Python (httpx)

**Async streaming client:**
```python
import httpx
import base64
import json

async def translate_audio_streaming(
    audio_path: str,
    source_lang: str,
    target_lang: str,
    speaker_gender: str = "female",
    api_url: str = "http://localhost:8000"
):
    """
    Translate audio with SSE streaming.
    
    Returns:
        tuple: (audio_bytes, transcription, translation)
    """
    url = f"{api_url}/api/v1/translate-audio"
    
    files = {"audio": open(audio_path, "rb")}
    data = {
        "source_lang": source_lang,
        "target_lang": target_lang,
        "speaker_gender": speaker_gender,
        "stream": True
    }
    
    transcription = None
    translation = None
    audio_chunks = []
    
    async with httpx.AsyncClient(timeout=300.0) as client:
        async with client.stream("POST", url, files=files, data=data) as response:
            response.raise_for_status()
            
            # Get metadata from headers
            if "X-Transcription" in response.headers:
                transcription = base64.b64decode(
                    response.headers["X-Transcription"]
                ).decode('utf-8')
            
            if "X-Translation" in response.headers:
                translation = base64.b64decode(
                    response.headers["X-Translation"]
                ).decode('utf-8')
            
            # Parse SSE stream
            async for line in response.aiter_lines():
                if line.startswith("data: "):
                    data_content = line[6:]
                    
                    # Skip JSON metadata
                    if data_content.startswith("{"):
                        continue
                    
                    # Decode base64 audio
                    try:
                        audio_chunk = base64.b64decode(data_content)
                        audio_chunks.append(audio_chunk)
                    except Exception:
                        pass
    
    audio_bytes = b''.join(audio_chunks)
    return audio_bytes, transcription, translation


# Usage
import asyncio

async def main():
    audio_bytes, transcription, translation = await translate_audio_streaming(
        audio_path="japanese_audio.wav",
        source_lang="ja",
        target_lang="en",
        speaker_gender="female"
    )
    
    print(f"Transcription: {transcription}")
    print(f"Translation: {translation}")
    print(f"Audio size: {len(audio_bytes)} bytes")
    
    # Save audio
    with open("output.pcm", "wb") as f:
        f.write(audio_bytes)
    
    # Convert to WAV
    import subprocess
    subprocess.run([
        "ffmpeg", "-f", "f32le", "-ar", "24000", "-ac", "1",
        "-i", "output.pcm", "-y", "output.wav"
    ])

asyncio.run(main())
```

**Non-streaming client:**
```python
import httpx
import base64

def translate_audio(
    audio_path: str,
    source_lang: str,
    target_lang: str,
    speaker_gender: str = "female",
    api_url: str = "http://localhost:8000"
):
    """
    Translate audio without streaming.
    
    Returns:
        tuple: (audio_bytes, transcription, translation, processing_time)
    """
    url = f"{api_url}/api/v1/translate-audio"
    
    with open(audio_path, "rb") as audio_file:
        files = {"audio": audio_file}
        data = {
            "source_lang": source_lang,
            "target_lang": target_lang,
            "speaker_gender": speaker_gender,
            "stream": False
        }
        
        response = httpx.post(url, files=files, data=data, timeout=300.0)
        response.raise_for_status()
        
        # Get audio bytes
        audio_bytes = response.content
        
        # Get metadata from headers
        transcription = base64.b64decode(
            response.headers["X-Transcription"]
        ).decode('utf-8')
        
        translation = base64.b64decode(
            response.headers["X-Translation"]
        ).decode('utf-8')
        
        processing_time = float(response.headers.get("X-Processing-Time", 0))
        
        return audio_bytes, transcription, translation, processing_time


# Usage
audio, trans, transl, time_ms = translate_audio(
    audio_path="input.wav",
    source_lang="ja",
    target_lang="en",
    speaker_gender="female"
)

print(f"Transcription: {trans}")
print(f"Translation: {transl}")
print(f"Processing time: {time_ms:.2f}ms")

# Save audio
with open("output.pcm", "wb") as f:
    f.write(audio)
```

---

### JavaScript (Node.js)

**Using axios with streaming:**
```javascript
const axios = require('axios');
const fs = require('fs');
const FormData = require('form-data');

async function translateAudio(audioPath, sourceLang, targetLang, speakerGender = 'female') {
  const form = new FormData();
  form.append('audio', fs.createReadStream(audioPath));
  form.append('source_lang', sourceLang);
  form.append('target_lang', targetLang);
  form.append('speaker_gender', speakerGender);
  form.append('stream', 'true');

  try {
    const response = await axios.post(
      'http://localhost:8000/api/v1/translate-audio',
      form,
      {
        headers: form.getHeaders(),
        responseType: 'stream',
        timeout: 300000
      }
    );

    // Get metadata from headers
    const transcription = Buffer.from(
      response.headers['x-transcription'],
      'base64'
    ).toString('utf-8');
    
    const translation = Buffer.from(
      response.headers['x-translation'],
      'base64'
    ).toString('utf-8');

    console.log('Transcription:', transcription);
    console.log('Translation:', translation);

    // Save SSE stream
    const outputStream = fs.createWriteStream('output.sse');
    response.data.pipe(outputStream);

    return new Promise((resolve, reject) => {
      outputStream.on('finish', () => {
        console.log('SSE stream saved to output.sse');
        resolve();
      });
      outputStream.on('error', reject);
    });

  } catch (error) {
    console.error('Error:', error.message);
    if (error.response) {
      console.error('Status:', error.response.status);
      console.error('Data:', error.response.data);
    }
    throw error;
  }
}

// Usage
translateAudio('japanese_audio.wav', 'ja', 'en', 'female')
  .then(() => console.log('Translation complete'))
  .catch(error => console.error('Translation failed:', error));
```

---

### JavaScript (Browser with fetch)

**Streaming with fetch API:**
```javascript
async function translateAudioStream(audioFile, sourceLang, targetLang, speakerGender = 'female') {
  const formData = new FormData();
  formData.append('audio', audioFile);
  formData.append('source_lang', sourceLang);
  formData.append('target_lang', targetLang);
  formData.append('speaker_gender', speakerGender);
  formData.append('stream', 'true');

  try {
    const response = await fetch('http://localhost:8000/api/v1/translate-audio', {
      method: 'POST',
      body: formData
    });

    if (!response.ok) {
      throw new Error(`HTTP error! status: ${response.status}`);
    }

    // Get metadata from headers
    const transcription = atob(response.headers.get('x-transcription'));
    const translation = atob(response.headers.get('x-translation'));
    
    console.log('Transcription:', transcription);
    console.log('Translation:', translation);

    // Read SSE stream
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    const audioChunks = [];

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      const chunk = decoder.decode(value);
      const lines = chunk.split('\n');

      for (const line of lines) {
        if (line.startsWith('data: ')) {
          const data = line.substring(6);
          
          // Skip JSON metadata
          if (data.startsWith('{')) continue;
          
          // Decode base64 audio
          try {
            const binaryString = atob(data);
            const bytes = new Uint8Array(binaryString.length);
            for (let i = 0; i < binaryString.length; i++) {
              bytes[i] = binaryString.charCodeAt(i);
            }
            audioChunks.push(bytes);
          } catch (e) {
            // Skip invalid chunks
          }
        }
      }
    }

    // Combine audio chunks
    const totalLength = audioChunks.reduce((acc, arr) => acc + arr.length, 0);
    const combinedAudio = new Uint8Array(totalLength);
    let offset = 0;
    for (const chunk of audioChunks) {
      combinedAudio.set(chunk, offset);
      offset += chunk.length;
    }

    // Create downloadable audio file
    const blob = new Blob([combinedAudio], { type: 'audio/pcm' });
    const url = URL.createObjectURL(blob);
    
    return {
      audioUrl: url,
      audioBlob: blob,
      transcription,
      translation
    };

  } catch (error) {
    console.error('Translation error:', error);
    throw error;
  }
}

// Usage with file input
document.getElementById('audioFile').addEventListener('change', async (event) => {
  const file = event.target.files[0];
  if (!file) return;

  try {
    const result = await translateAudioStream(file, 'ja', 'en', 'female');
    
    console.log('Transcription:', result.transcription);
    console.log('Translation:', result.translation);
    
    // Download audio
    const a = document.createElement('a');
    a.href = result.audioUrl;
    a.download = 'translated_audio.pcm';
    a.click();
    
  } catch (error) {
    console.error('Error:', error);
  }
});
```

---

### Go

**HTTP client with streaming:**
```go
package main

import (
    "bufio"
    "bytes"
    "encoding/base64"
    "encoding/json"
    "fmt"
    "io"
    "mime/multipart"
    "net/http"
    "os"
    "strings"
)

type TranslationResult struct {
    AudioBytes    []byte
    Transcription string
    Translation   string
}

func translateAudio(audioPath, sourceLang, targetLang, speakerGender string) (*TranslationResult, error) {
    // Create multipart form
    body := &bytes.Buffer{}
    writer := multipart.NewWriter(body)
    
    // Add audio file
    audioFile, err := os.Open(audioPath)
    if err != nil {
        return nil, err
    }
    defer audioFile.Close()
    
    part, err := writer.CreateFormFile("audio", audioPath)
    if err != nil {
        return nil, err
    }
    io.Copy(part, audioFile)
    
    // Add form fields
    writer.WriteField("source_lang", sourceLang)
    writer.WriteField("target_lang", targetLang)
    writer.WriteField("speaker_gender", speakerGender)
    writer.WriteField("stream", "true")
    
    err = writer.Close()
    if err != nil {
        return nil, err
    }
    
    // Make request
    req, err := http.NewRequest("POST", "http://localhost:8000/api/v1/translate-audio", body)
    if err != nil {
        return nil, err
    }
    req.Header.Set("Content-Type", writer.FormDataContentType())
    
    client := &http.Client{}
    resp, err := client.Do(req)
    if err != nil {
        return nil, err
    }
    defer resp.Body.Close()
    
    if resp.StatusCode != http.StatusOK {
        return nil, fmt.Errorf("HTTP error: %d", resp.StatusCode)
    }
    
    // Get metadata from headers
    transcriptionB64 := resp.Header.Get("X-Transcription")
    translationB64 := resp.Header.Get("X-Translation")
    
    transcription, _ := base64.StdEncoding.DecodeString(transcriptionB64)
    translation, _ := base64.StdEncoding.DecodeString(translationB64)
    
    // Parse SSE stream
    var audioChunks [][]byte
    scanner := bufio.NewScanner(resp.Body)
    
    for scanner.Scan() {
        line := scanner.Text()
        
        if strings.HasPrefix(line, "data: ") {
            data := strings.TrimPrefix(line, "data: ")
            
            // Skip JSON metadata
            if strings.HasPrefix(data, "{") {
                continue
            }
            
            // Decode base64 audio
            audioChunk, err := base64.StdEncoding.DecodeString(data)
            if err == nil {
                audioChunks = append(audioChunks, audioChunk)
            }
        }
    }
    
    // Combine audio chunks
    var audioBytes []byte
    for _, chunk := range audioChunks {
        audioBytes = append(audioBytes, chunk...)
    }
    
    return &TranslationResult{
        AudioBytes:    audioBytes,
        Transcription: string(transcription),
        Translation:   string(translation),
    }, nil
}

func main() {
    result, err := translateAudio("input.wav", "ja", "en", "female")
    if err != nil {
        fmt.Println("Error:", err)
        return
    }
    
    fmt.Println("Transcription:", result.Transcription)
    fmt.Println("Translation:", result.Translation)
    fmt.Printf("Audio size: %d bytes\n", len(result.AudioBytes))
    
    // Save audio
    err = os.WriteFile("output.pcm", result.AudioBytes, 0644)
    if err != nil {
        fmt.Println("Error saving audio:", err)
    }
}
```

---

## Error Handling

### Error Response Format

When an error occurs, the API returns a JSON error response:

```json
{
  "detail": "Error message describing what went wrong"
}
```

### Common Error Codes

| Status Code | Error Type | Description | Solution |
|-------------|------------|-------------|----------|
| 400 | Bad Request | Invalid parameters or audio format | Check request parameters and audio file |
| 413 | Payload Too Large | Audio file exceeds size limit | Reduce audio file size or duration |
| 415 | Unsupported Media Type | Audio format not supported | Convert to supported format (WAV, MP3, etc.) |
| 422 | Unprocessable Entity | Validation error | Fix validation errors in request |
| 500 | Internal Server Error | Server processing error | Check server logs, retry request |
| 503 | Service Unavailable | Service not ready | Wait for service to become ready |

### Error Handling Examples

**Python:**
```python
import httpx

try:
    response = httpx.post(url, files=files, data=data, timeout=300.0)
    response.raise_for_status()
    # Process response...
    
except httpx.HTTPStatusError as e:
    if e.response.status_code == 400:
        print(f"Bad request: {e.response.json()['detail']}")
    elif e.response.status_code == 500:
        print("Server error, please try again later")
    else:
        print(f"HTTP error {e.response.status_code}: {e}")
        
except httpx.TimeoutException:
    print("Request timed out")
    
except httpx.RequestError as e:
    print(f"Request failed: {e}")
```

**JavaScript:**
```javascript
try {
  const response = await fetch(url, { method: 'POST', body: formData });
  
  if (!response.ok) {
    const error = await response.json();
    
    if (response.status === 400) {
      console.error('Bad request:', error.detail);
    } else if (response.status === 500) {
      console.error('Server error, please try again later');
    } else {
      console.error(`HTTP ${response.status}:`, error.detail);
    }
    
    throw new Error(error.detail);
  }
  
  // Process response...
  
} catch (error) {
  if (error.name === 'AbortError') {
    console.error('Request timeout');
  } else if (error.name === 'TypeError') {
    console.error('Network error:', error.message);
  } else {
    console.error('Error:', error.message);
  }
}
```

### Validation Errors

**Invalid language code:**
```json
{
  "detail": "Unsupported ISO language code: xyz"
}
```

**Invalid speaker gender:**
```json
{
  "detail": "Invalid speaker_gender 'other'. Must be 'male' or 'female'."
}
```

**Audio too long:**
```json
{
  "detail": "Audio duration (360.5s) exceeds maximum (300s)"
}
```

---

## Best Practices

### 1. Timeout Configuration

Set appropriate timeouts for long-running requests:

**Python:**
```python
async with httpx.AsyncClient(timeout=300.0) as client:
    # timeout in seconds
```

**JavaScript:**
```javascript
axios.post(url, data, {
  timeout: 300000  // timeout in milliseconds
})
```

### 2. Error Handling

Always handle errors gracefully:
- Catch network errors
- Handle HTTP status codes
- Parse error messages
- Implement retry logic for transient errors

### 3. Audio Preprocessing

For best results:
- Convert audio to WAV format if possible
- Use mono audio (single channel)
- Use 16kHz or 24kHz sample rate
- Ensure audio duration is under 5 minutes
- Remove long silences

### 4. Streaming vs Non-Streaming

**Use streaming when:**
- You need real-time playback
- Audio output is long
- You want to display progress
- Building browser-based applications

**Use non-streaming when:**
- You need the complete audio file
- Processing small audio clips
- Simplicity is more important than real-time

### 5. Metadata Extraction

Always decode and log metadata:
```python
# Get transcription and translation from headers
transcription = base64.b64decode(
    response.headers["X-Transcription"]
).decode('utf-8')

# Log for debugging
logger.info(f"Transcription: {transcription}")
logger.info(f"Translation: {translation}")
```

### 6. Audio Format Conversion

Convert PCM to WAV for standard players:
```bash
ffmpeg -f f32le -ar 24000 -ac 1 -i audio.pcm output.wav
```

Or use libraries:
```python
import soundfile as sf
import numpy as np

# Load PCM
with open('audio.pcm', 'rb') as f:
    audio_data = np.frombuffer(f.read(), dtype=np.float32)

# Save as WAV
sf.write('output.wav', audio_data, 24000)
```

### 7. Connection Pooling

Reuse HTTP clients for multiple requests:
```python
# Good - reuse client
async with httpx.AsyncClient() as client:
    for audio_file in audio_files:
        response = await client.post(url, files=files, data=data)
        # Process response...

# Bad - create new client for each request
for audio_file in audio_files:
    async with httpx.AsyncClient() as client:
        response = await client.post(url, files=files, data=data)
```

### 8. Language Code Validation

Validate language codes before making requests:
```python
SUPPORTED_LANGUAGES = {
    'en', 'ja', 'hi', 'es', 'fr', 'de', 'zh', 'ko', 'pt', 'ru', 'ar', 'it'
    # ... more languages
}

def validate_language(lang_code: str) -> bool:
    return lang_code.lower() in SUPPORTED_LANGUAGES

if not validate_language(source_lang):
    raise ValueError(f"Unsupported language: {source_lang}")
```

---

## Rate Limiting

Currently, the API does not enforce rate limiting. However, consider:

- **Request timeouts**: Each request can take 10-60 seconds depending on audio length
- **Server capacity**: Limit concurrent requests based on server resources
- **Audio size limits**: Maximum 50MB per request
- **Audio duration limits**: Maximum 300 seconds (5 minutes) per request

**Recommended client-side rate limiting:**
- Maximum 5 concurrent requests
- Implement exponential backoff for retry logic
- Queue requests and process sequentially for large batches

---

## Troubleshooting

### Issue: SSE Stream Contains Binary Data

**Symptom:** Receiving binary data instead of SSE text format

**Solution:**
- Use `-N` flag with curl for proper streaming
- Save to file instead of displaying in terminal
- Use `--output` flag: `curl -N ... --output output.sse`

### Issue: Audio Playback Fails

**Symptom:** Decoded audio doesn't play or sounds distorted

**Solution:**
- Verify correct audio format parameters:
  ```bash
  ffplay -f f32le -ar 24000 -ac 1 audio.pcm
  ```
- Convert to WAV for standard players:
  ```bash
  ffmpeg -f f32le -ar 24000 -ac 1 -i audio.pcm output.wav
  ```

### Issue: Request Timeout

**Symptom:** Request times out before completion

**Solution:**
- Increase client timeout (recommended: 300 seconds)
- Use shorter audio clips (under 2 minutes)
- Check network connectivity
- Verify server is running and healthy

### Issue: Cannot Decode Headers

**Symptom:** Base64 decoding fails for transcription/translation headers

**Solution:**
- Ensure headers are present in response
- Use proper base64 decoding (standard encoding)
- Handle missing headers gracefully:
  ```python
  header_value = response.headers.get("X-Transcription")
  if header_value:
      text = base64.b64decode(header_value).decode('utf-8')
  ```

### Issue: Language Not Supported

**Symptom:** `Unsupported ISO language code` error

**Solution:**
- Check supported languages list
- Use ISO 639-1 codes (e.g., "ja", not "jpn")
- Some languages may not have TTS support (will fall back to English)

### Issue: Empty Audio Output

**Symptom:** Audio file is created but has no content

**Solution:**
- Check API logs for TTS errors
- Verify Cartesia API key is valid
- Ensure translation produced valid text
- Check if SSE stream completed successfully

---

## Additional Resources

- **Main README**: [../README.md](../README.md) - Full project documentation
- **Testing Guide**: [README_TESTING.md](README_TESTING.md) - Testing instructions
- **SSE Format**: [SSE_FORMAT.md](SSE_FORMAT.md) - Detailed SSE protocol
- **API Documentation**: http://localhost:8000/docs (when server is running)

---

## Support

For API integration support:
- Check the troubleshooting section above
- Review code examples for your language
- Test with the provided test scripts
- Check server logs for detailed error messages

---

**Happy integrating! 🚀**
