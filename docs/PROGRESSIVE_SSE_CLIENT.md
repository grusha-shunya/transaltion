# Progressive SSE Streaming - Client Guide

## Overview

The Audio Translation API now supports **progressive SSE streaming** when `stream=true`. Instead of waiting for all processing to complete, you receive events in real-time as each stage finishes:

1. **`processing_start`** - Pipeline started
2. **`transcription`** - Transcription available (ASR complete)
3. **`translation`** - Translation available (Translation complete)
4. **Audio chunks** - TTS audio streams (as generated)
5. **`done`** - Processing complete

This allows for **immediate UI updates** and **better user experience** with progressive feedback.

## SSE Stream Format

### Event 1: Processing Start
```
event: processing_start
data: {"status": "processing", "stage": "started", "request_id": "abc123"}

```

### Event 2: Transcription (as soon as ASR completes)
```
event: transcription
data: {"transcription": "僕は朝は卵豆腐とあとサラダ", "detected_language": "ja", "source_language": "ja", "processing_time_ms": 984.65}

```

### Event 3: Translation (as soon as translation completes)
```
event: translation
data: {"translation": "I'll have some egg tofu in the morning and salad", "source_language": "ja", "target_language": "en", "speaker_gender": "female", "processing_time_ms": 143.86}

```

### Event 4: Audio Chunks (streaming)
```
data: dHdlRXVhbmx2N3l4SHo2OWRvS0p2WWp2cWIxQnBLeTly...

data: T3FlRXVhbmx2N3l4SHo2OWRvS0p2WWp2cWIxQnBLeTly...

```

### Event 5: Done
```
event: done
data: {"status": "complete", "total_audio_chunks": 23, "total_audio_bytes": 298700, "processing_times": {"asr_ms": 984.65, "translation_ms": 143.86}}

```

### Event 6: Error (if error occurs)
```
event: error
data: {"status": "error", "error": "Error message", "error_type": "ValueError"}

```

## JavaScript/Browser Client

### Complete Example with Progressive Updates

```javascript
const eventSource = new EventSource('http://localhost:8000/api/v1/translate-audio?' + new URLSearchParams({
  source_lang: 'ja',
  target_lang: 'en',
  speaker_gender: 'female',
  stream: 'true'
}));

// Track state
let transcription = '';
let translation = '';
const audioChunks = [];
let processingStarted = false;

// 1. Processing started
eventSource.addEventListener('processing_start', (event) => {
  const data = JSON.parse(event.data);
  console.log('Processing started:', data.request_id);
  
  // Update UI: Show loading indicator
  document.getElementById('status').textContent = 'Processing audio...';
  processingStarted = true;
});

// 2. Transcription available (ASR complete)
eventSource.addEventListener('transcription', (event) => {
  const data = JSON.parse(event.data);
  transcription = data.transcription;
  
  console.log('Transcription:', transcription);
  console.log('ASR time:', data.processing_time_ms, 'ms');
  
  // Update UI immediately with transcription
  document.getElementById('transcription').textContent = transcription;
  document.getElementById('status').textContent = 'Transcription complete, translating...';
});

// 3. Translation available (Translation complete)
eventSource.addEventListener('translation', (event) => {
  const data = JSON.parse(event.data);
  translation = data.translation;
  
  console.log('Translation:', translation);
  console.log('Translation time:', data.processing_time_ms, 'ms');
  
  // Update UI immediately with translation
  document.getElementById('translation').textContent = translation;
  document.getElementById('status').textContent = 'Translation complete, generating audio...';
});

// 4. Audio chunks (TTS streaming)
eventSource.onmessage = (event) => {
  // Regular data events are audio chunks (base64)
  const base64Audio = event.data;
  
  // Skip if it's JSON (would be caught by named events)
  if (base64Audio.startsWith('{')) return;
  
  // Decode base64 to audio bytes
  const audioBytes = Uint8Array.from(atob(base64Audio), c => c.charCodeAt(0));
  audioChunks.push(audioBytes);
  
  console.log('Audio chunk received:', audioBytes.length, 'bytes');
  
  // Optionally: Stream audio in real-time using Web Audio API
  // playAudioChunk(audioBytes);
});

// 5. Processing complete
eventSource.addEventListener('done', (event) => {
  const data = JSON.parse(event.data);
  console.log('Processing complete!');
  console.log('Total audio chunks:', data.total_audio_chunks);
  console.log('Total audio bytes:', data.total_audio_bytes);
  console.log('Total times:', data.processing_times);
  
  // Update UI
  document.getElementById('status').textContent = 'Complete!';
  
  // Combine all audio chunks and play
  const fullAudio = new Blob(audioChunks, { type: 'audio/pcm' });
  playAudio(fullAudio);
  
  // Close connection
  eventSource.close();
});

// 6. Error handling
eventSource.addEventListener('error', (event) => {
  if (event.data) {
    const data = JSON.parse(event.data);
    console.error('Error:', data.error);
    document.getElementById('status').textContent = `Error: ${data.error}`;
  } else {
    console.error('Connection error');
  }
  eventSource.close();
});

// Audio playback function (simplified)
function playAudio(audioBlob) {
  const audioContext = new AudioContext({ sampleRate: 24000 });
  
  audioBlob.arrayBuffer().then(buffer => {
    // Convert PCM float32 to AudioBuffer
    audioContext.decodeAudioData(buffer, (audioBuffer) => {
      const source = audioContext.createBufferSource();
      source.buffer = audioBuffer;
      source.connect(audioContext.destination);
      source.start();
    });
  });
}
```

### React Component Example

```jsx
import { useState, useEffect } from 'react';

function ProgressiveTranslation({ audioFile, sourceLang, targetLang }) {
  const [status, setStatus] = useState('idle');
  const [transcription, setTranscription] = useState('');
  const [translation, setTranslation] = useState('');
  const [audioChunks, setAudioChunks] = useState([]);
  const [processingTimes, setProcessingTimes] = useState({});

  useEffect(() => {
    if (!audioFile) return;

    const formData = new FormData();
    formData.append('audio', audioFile);
    formData.append('source_lang', sourceLang);
    formData.append('target_lang', targetLang);
    formData.append('speaker_gender', 'female');
    formData.append('stream', 'true');

    // For POST with EventSource, we need to use fetch with stream
    fetch('http://localhost:8000/api/v1/translate-audio', {
      method: 'POST',
      body: formData,
    }).then(response => {
      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      
      function readStream() {
        reader.read().then(({ done, value }) => {
          if (done) return;
          
          const chunk = decoder.decode(value);
          const lines = chunk.split('\n');
          
          for (const line of lines) {
            if (line.startsWith('event: processing_start')) {
              setStatus('processing');
            } else if (line.startsWith('event: transcription')) {
              const dataLine = lines[lines.indexOf(line) + 1];
              if (dataLine?.startsWith('data: ')) {
                const data = JSON.parse(dataLine.substring(6));
                setTranscription(data.transcription);
                setStatus('transcribed');
              }
            } else if (line.startsWith('event: translation')) {
              const dataLine = lines[lines.indexOf(line) + 1];
              if (dataLine?.startsWith('data: ')) {
                const data = JSON.parse(dataLine.substring(6));
                setTranslation(data.translation);
                setStatus('translated');
              }
            } else if (line.startsWith('data: ') && !line.includes('{')) {
              // Audio chunk
              const base64Audio = line.substring(6);
              const audioBytes = Uint8Array.from(atob(base64Audio), c => c.charCodeAt(0));
              setAudioChunks(prev => [...prev, audioBytes]);
            } else if (line.startsWith('event: done')) {
              setStatus('complete');
            }
          }
          
          readStream();
        });
      }
      
      readStream();
    });
  }, [audioFile, sourceLang, targetLang]);

  return (
    <div>
      <div>Status: {status}</div>
      {transcription && (
        <div>
          <h3>Transcription:</h3>
          <p>{transcription}</p>
        </div>
      )}
      {translation && (
        <div>
          <h3>Translation:</h3>
          <p>{translation}</p>
        </div>
      )}
      {audioChunks.length > 0 && (
        <div>Audio chunks received: {audioChunks.length}</div>
      )}
    </div>
  );
}
```

## Python Client

```python
import httpx
import json
import base64
import asyncio

async def progressive_translation_stream(
    audio_file_path: str,
    source_lang: str = "ja",
    target_lang: str = "en",
    speaker_gender: str = "female"
):
    """
    Stream translation with progressive updates.
    """
    url = "http://localhost:8000/api/v1/translate-audio"
    
    files = {"audio": open(audio_file_path, "rb")}
    data = {
        "source_lang": source_lang,
        "target_lang": target_lang,
        "speaker_gender": speaker_gender,
        "stream": True
    }
    
    transcription = None
    translation = None
    audio_chunks = []
    
    async with httpx.AsyncClient(timeout=120.0) as client:
        async with client.stream("POST", url, files=files, data=data) as response:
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
                    
                    if current_event == "processing_start":
                        data_json = json.loads(data_content)
                        print(f"✓ Processing started: {data_json['request_id']}")
                    
                    elif current_event == "transcription":
                        data_json = json.loads(data_content)
                        transcription = data_json["transcription"]
                        print(f"\n✓ Transcription ({data_json['processing_time_ms']:.0f}ms):")
                        print(f"  {transcription}")
                    
                    elif current_event == "translation":
                        data_json = json.loads(data_content)
                        translation = data_json["translation"]
                        print(f"\n✓ Translation ({data_json['processing_time_ms']:.0f}ms):")
                        print(f"  {translation}")
                        print(f"\n✓ Generating audio (gender: {data_json['speaker_gender']})...")
                    
                    elif current_event == "done":
                        data_json = json.loads(data_content)
                        print(f"\n✓ Complete!")
                        print(f"  Total chunks: {data_json['total_audio_chunks']}")
                        print(f"  Total bytes: {data_json['total_audio_bytes']:,}")
                        print(f"  ASR time: {data_json['processing_times']['asr_ms']:.0f}ms")
                        print(f"  Translation time: {data_json['processing_times']['translation_ms']:.0f}ms")
                        break
                    
                    elif current_event == "error":
                        data_json = json.loads(data_content)
                        print(f"\n✗ Error: {data_json['error']}")
                        break
                    
                    else:
                        # Regular data event = audio chunk
                        if not data_content.startswith('{'):
                            audio_chunk = base64.b64decode(data_content)
                            audio_chunks.append(audio_chunk)
                            print(f"\r  Receiving audio: {len(audio_chunks)} chunks", end="")
                    
                    current_event = None
    
    # Save audio
    if audio_chunks:
        audio_bytes = b''.join(audio_chunks)
        with open("translated_audio.pcm", "wb") as f:
            f.write(audio_bytes)
        print(f"\n\n✓ Audio saved to: translated_audio.pcm")
    
    return {
        "transcription": transcription,
        "translation": translation,
        "audio_path": "translated_audio.pcm" if audio_chunks else None
    }

# Usage
if __name__ == "__main__":
    result = asyncio.run(progressive_translation_stream(
        "japanese_audio.wav",
        source_lang="ja",
        target_lang="en",
        speaker_gender="female"
    ))
    
    print("\nResults:")
    print(f"Transcription: {result['transcription']}")
    print(f"Translation: {result['translation']}")
```

## curl Example

```bash
# Progressive SSE stream
curl -N -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@japanese_audio.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "speaker_gender=female" \
  -F "stream=true"

# Output:
# event: processing_start
# data: {"status": "processing", "stage": "started", "request_id": "abc123"}
#
# event: transcription
# data: {"transcription": "僕は朝は卵豆腐とあとサラダ", ...}
#
# event: translation
# data: {"translation": "I'll have some egg tofu...", ...}
#
# data: dHdlRXVhbmx2N3l4SHo...
# data: T3FlRXVhbmx2N3l4SHo...
# ...
# event: done
# data: {"status": "complete", ...}
```

## Benefits of Progressive SSE

### 1. **Immediate User Feedback**
- Show transcription as soon as ASR completes (~1s)
- Show translation as soon as it's available (~1.2s)
- Start playing audio as it's generated

### 2. **Better UX**
- Users see progress in real-time
- No "black box" waiting period
- Can cancel if transcription is wrong

### 3. **Lower Perceived Latency**
- First text appears in ~1 second
- User can read translation while audio generates
- Feels much faster than waiting for everything

### 4. **Progressive Enhancement**
- Can display partial results
- Can implement "edit translation" before TTS
- Can provide feedback at each stage

## Timeline Comparison

### Old Approach (All at End):
```
[0s] ========== Waiting ==========  [5s] All results
     ASR + Translation + TTS
```

### New Progressive Approach:
```
[0s] [1s]            [1.2s]         [5s]
     ↓               ↓              ↓
     Transcription  Translation    Audio
```

**User sees first result 4x faster!**

## Migration Guide

### For Existing Clients

**Old format** (still works with `stream=false` or old endpoints):
```
event: metadata
data: {"transcription": "...", "translation": "...", ...}

data: <audio>
data: <audio>
...
event: done
```

**New progressive format** (`stream=true`):
```
event: processing_start
data: {...}

event: transcription  ← NEW: Available immediately
data: {...}

event: translation    ← NEW: Available immediately
data: {...}

data: <audio>
data: <audio>
...
event: done
```

### Backward Compatibility

Headers still include metadata for simple clients:
- `X-Request-ID`
- `X-Source-Language`
- `X-Target-Language`
- `X-Speaker-Gender`

## Error Handling

Errors are sent as SSE events:

```javascript
eventSource.addEventListener('error', (event) => {
  if (event.data) {
    const error = JSON.parse(event.data);
    console.error(`${error.error_type}: ${error.error}`);
    // Show error to user
  }
  eventSource.close();
});
```

## Audio Format

Audio chunks are PCM float32:
- **Encoding**: pcm_f32le
- **Sample Rate**: 24000 Hz
- **Channels**: 1 (mono)
- **Format**: Base64-encoded in SSE

Convert with ffmpeg:
```bash
ffmpeg -f f32le -ar 24000 -ac 1 -i audio.pcm output.wav
```

## Complete Example Output

```
event: processing_start
data: {"status": "processing", "stage": "started", "request_id": "abc123"}

event: transcription
data: {"transcription": "僕は朝は卵豆腐とあとサラダ", "detected_language": "ja", "source_language": "ja", "processing_time_ms": 984.65}

event: translation
data: {"translation": "I'll have some egg tofu in the morning and salad", "source_language": "ja", "target_language": "en", "speaker_gender": "female", "processing_time_ms": 143.86}

data: dHdlRXVhbmx2N3l4SHo2OWRvS0p2WWp2cWIxQnBLeTly...
data: T3FlRXVhbmx2N3l4SHo2OWRvS0p2WWp2cWIxQnBLeTly...
... (23 more audio chunks)

event: done
data: {"status": "complete", "total_audio_chunks": 23, "total_audio_bytes": 298700, "processing_times": {"asr_ms": 984.65, "translation_ms": 143.86}}
```

## Summary

✅ **Progressive updates** - See results as they're available
✅ **Better UX** - Lower perceived latency
✅ **Real-time feedback** - Know what's happening
✅ **Backward compatible** - Old clients still work
✅ **Standard SSE** - Works with all SSE libraries

The progressive SSE format provides a much better user experience by showing results immediately as each processing stage completes!
