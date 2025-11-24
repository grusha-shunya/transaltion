# SSE Streaming Implementation - Complete

## Overview

The Audio Translation API now properly supports SSE (Server-Sent Events) streaming with base64-encoded audio chunks.

## What Was Fixed

### Problem
- API was streaming raw binary audio bytes
- This broke SSE format (SSE requires text, not binary)
- curl showed "binary output" warnings
- No audio was being received (0 chunks logged)

### Solution
- Implemented proper SSE format with base64-encoded audio
- Added `stream_cartesia_tts_sse()` function to wrap audio in SSE format
- Changed media type from `audio/pcm` to `text/event-stream`
- Added `Cache-Control: no-cache` header for SSE

## SSE Format

The API now returns:

```
data: <base64_encoded_audio_chunk_1>

data: <base64_encoded_audio_chunk_2>

data: <base64_encoded_audio_chunk_3>

event: done
data: {"status": "complete"}
```

## Files Created

1. **`sse_client_decoder.py`** - Python client to decode SSE audio
   - Reads SSE file and extracts base64 audio chunks
   - Can decode existing files or stream from stdin
   - Outputs raw PCM audio

2. **`test_sse_streaming.sh`** - Complete test script
   - Tests health endpoint
   - Calls translation API with SSE streaming
   - Decodes SSE to PCM
   - Converts to WAV (if ffmpeg available)
   - Shows test summary

3. **`README_CLIENT.md`** - Client documentation
   - Usage examples for all client types
   - JavaScript/browser examples
   - Python client examples
   - Audio playback instructions

## Usage

### Test the API

```bash
# Run the complete test
./test_sse_streaming.sh
```

### Manual Testing

```bash
# 1. Call API and save SSE stream
curl -N -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@0024_001_telephone_11.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "stream=true" \
  --output output.sse

# 2. Verify SSE format (should show "data: <base64>")
head -20 output.sse

# 3. Decode to audio
python sse_client_decoder.py --file output.sse --output audio.pcm

# 4. Convert to WAV and play
ffmpeg -f f32le -ar 24000 -ac 1 -i audio.pcm audio.wav
ffplay audio.wav
```

### One-Liner (Stream and Decode)

```bash
curl -N -X POST "http://localhost:8000/api/v1/translate-audio" \
  -F "audio=@0024_001_telephone_11.wav" \
  -F "source_lang=ja" \
  -F "target_lang=en" \
  -F "stream=true" \
  | python sse_client_decoder.py --stdin --output audio.pcm
```

## Code Changes

### 1. Updated `api/endpoints/translate.py`

Added `stream_cartesia_tts_sse()`:
- Receives raw audio chunks from `tts_service.synthesize_stream()`
- Base64-encodes each chunk
- Wraps in SSE format: `data: <base64>\n\n`
- Sends `event: done` when complete

Changed streaming response:
- Media type: `text/event-stream` (was `audio/pcm`)
- Uses `stream_cartesia_tts_sse()` instead of `stream_cartesia_tts()`
- Added `Cache-Control: no-cache` header

### 2. Updated `services/tts_service.py`

Fixed Cartesia SSE parsing:
- Now correctly parses `event: chunk` followed by `data: {...}`
- Extracts audio from JSON `data` field (not `audio` field)
- Handles `event: done` properly
- Better error handling and logging

## Testing Checklist

- [ ] Start the API: `python main.py`
- [ ] Run test script: `./test_sse_streaming.sh`
- [ ] Verify SSE format: `head output.sse` (should show `data: <base64>`)
- [ ] Decode audio: `python sse_client_decoder.py --file output.sse --output audio.pcm`
- [ ] Play audio: `ffplay -f f32le -ar 24000 -ac 1 audio.pcm`
- [ ] Verify translation quality (listen to the audio)

## Expected Output

### SSE File Format (text)
```
data: dHdlRXVhbmx2N3l4SHo2OWRvS0p2WWp2cWIxQnBLeTly...

data: T3FlRXVhbmx2N3l4SHo2OWRvS0p2WWp2cWIxQnBLeTly...

event: done
data: {"status": "complete"}
```

### Logs (should show chunks received)
```json
{"message": "tts_streaming_start", "request_id": "...", "format": "SSE"}
{"message": "tts_chunk_received", "chunk_index": 1, "chunk_size_bytes": 4096}
{"message": "tts_chunk_received", "chunk_index": 2, "chunk_size_bytes": 4096}
...
{"message": "tts_streaming_complete", "total_chunks": 75}
```

## Audio Format

- **Container**: Raw PCM
- **Encoding**: 32-bit float little-endian
- **Sample Rate**: 24000 Hz
- **Channels**: 1 (mono)

## Next Steps

1. Test with different languages
2. Test with longer audio files
3. Implement JavaScript client for browser usage
4. Add audio format conversion options
5. Add caching for frequently translated content

## Troubleshooting

### No chunks received (total_chunks: 0)

**Cause**: Cartesia SSE parsing issue

**Check**: Look at logs for "tts_chunk_received" messages

**Solution**: Verify Cartesia API response format matches expected format

### Binary output instead of SSE text

**Cause**: Using old `stream_cartesia_tts()` instead of `stream_cartesia_tts_sse()`

**Solution**: Ensure the endpoint uses `stream_cartesia_tts_sse()` for streaming mode

### Audio plays too fast/slow

**Cause**: Wrong sample rate in playback

**Solution**: Use correct sample rate: `-ar 24000`

## Success Criteria

✅ SSE file contains text (base64), not binary
✅ Multiple `data: <base64>` lines in output
✅ Logs show chunks being received (> 0 chunks)
✅ Decoded audio can be played with ffplay
✅ Translation is accurate and clear

## Documentation

- **Client Guide**: See `README_CLIENT.md`
- **Testing Guide**: See `README_TESTING.md`
- **Quick Start**: See `QUICKSTART.md`
- **API Design**: See `API_DESIGN_PLAN.md`

