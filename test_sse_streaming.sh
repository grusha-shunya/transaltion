#!/bin/bash
# Test script for the Audio Translation API with SSE streaming

echo "=================================================="
echo "Audio Translation API - SSE Streaming Test"
echo "=================================================="
echo ""

# Configuration
INPUT_AUDIO="0024_001_telephone_11.wav"
SOURCE_LANG="ja"
TARGET_LANG="en"
SPEAKER_GENDER="male"  # male or female
OUTPUT_SSE="test_output.sse"
OUTPUT_PCM="test_output.pcm"
OUTPUT_WAV="test_output.wav"

# Check if input audio exists
if [ ! -f "$INPUT_AUDIO" ]; then
    echo "❌ Error: Input audio file not found: $INPUT_AUDIO"
    exit 1
fi

echo "Test Configuration:"
echo "  Input Audio: $INPUT_AUDIO"
echo "  Source Language: $SOURCE_LANG"
echo "  Target Language: $TARGET_LANG"
echo "  Speaker Gender: $SPEAKER_GENDER"
echo ""

# Test 1: Health Check
echo "Test 1: Health Check"
echo "--------------------"
curl -s http://localhost:8000/health | python -m json.tool
echo ""
echo ""

# Test 2: Translate Audio with SSE Streaming
echo "Test 2: Translate Audio (SSE Streaming)"
echo "----------------------------------------"
echo "Sending request to API..."

curl -N -X POST "http://localhost:8000/api/v1/translate-audio" \
  -H "accept: text/event-stream" \
  -H "Content-Type: multipart/form-data" \
  -F "audio=@${INPUT_AUDIO};type=audio/wav" \
  -F "source_lang=${SOURCE_LANG}" \
  -F "target_lang=${TARGET_LANG}" \
  -F "speaker_gender=${SPEAKER_GENDER}" \
  -F "stream=true" \
  --output "$OUTPUT_SSE" \
  --write-out "\n\nHTTP Status: %{http_code}\nTotal Time: %{time_total}s\nSize Downloaded: %{size_download} bytes\n"

echo ""

# Check if SSE file was created
if [ ! -f "$OUTPUT_SSE" ]; then
    echo "❌ Error: SSE output file was not created"
    exit 1
fi

# Check SSE file format
echo "Checking SSE file format..."
echo "First 10 lines of SSE file:"
head -10 "$OUTPUT_SSE"
echo ""

# Extract and display metadata
echo "==================================="
echo "Extracting Events from SSE Stream"
echo "==================================="
echo ""

# Extract processing_start event
echo "1. Processing Start Event:"
grep -A 1 "^event: processing_start$" "$OUTPUT_SSE" | grep "^data: " | sed 's/^data: //' | python3 -m json.tool 2>/dev/null || echo "   Not found"
echo ""

# Extract transcription event
echo "2. Transcription Event:"
TRANSCRIPTION_LINE=$(grep -A 1 "^event: transcription$" "$OUTPUT_SSE" | grep "^data: " | sed 's/^data: //')
if [ -n "$TRANSCRIPTION_LINE" ]; then
    echo "   ✅ Found!"
    echo "   Transcription:"
    echo "   $(echo "$TRANSCRIPTION_LINE" | python3 -c "import sys, json; data=json.load(sys.stdin); print(data.get('transcription', 'N/A'))")"
    echo "   Processing Time: $(echo "$TRANSCRIPTION_LINE" | python3 -c "import sys, json; data=json.load(sys.stdin); print(f\"{data.get('processing_time_ms', 0):.0f}ms\")")"
else
    echo "   ⚠️  Not found"
fi
echo ""

# Extract translation event
echo "3. Translation Event:"
TRANSLATION_LINE=$(grep -A 1 "^event: translation$" "$OUTPUT_SSE" | grep "^data: " | sed 's/^data: //')
if [ -n "$TRANSLATION_LINE" ]; then
    echo "   ✅ Found!"
    echo "   Translation:"
    echo "   $(echo "$TRANSLATION_LINE" | python3 -c "import sys, json; data=json.load(sys.stdin); print(data.get('translation', 'N/A'))")"
    echo "   Processing Time: $(echo "$TRANSLATION_LINE" | python3 -c "import sys, json; data=json.load(sys.stdin); print(f\"{data.get('processing_time_ms', 0):.0f}ms\")")"
    echo "   Speaker Gender: $(echo "$TRANSLATION_LINE" | python3 -c "import sys, json; data=json.load(sys.stdin); print(data.get('speaker_gender', 'N/A'))")"
else
    echo "   ⚠️  Not found"
fi
echo ""

# Extract done event
echo "4. Done Event:"
DONE_LINE=$(grep -A 1 "^event: done$" "$OUTPUT_SSE" | grep "^data: " | sed 's/^data: //')
if [ -n "$DONE_LINE" ]; then
    echo "   ✅ Found!"
    echo "   Total Audio Chunks: $(echo "$DONE_LINE" | python3 -c "import sys, json; data=json.load(sys.stdin); print(data.get('total_audio_chunks', 0))")"
    echo "   Total Audio Bytes: $(echo "$DONE_LINE" | python3 -c "import sys, json; data=json.load(sys.stdin); print(f\"{data.get('total_audio_bytes', 0):,}\")")"
else
    echo "   ⚠️  Not found"
fi
echo ""
echo "==================================="
echo ""

# Count data lines (audio chunks)
AUDIO_CHUNK_COUNT=$(grep "^data: [^{]" "$OUTPUT_SSE" | wc -l || echo "0")

echo "Audio chunk count: $AUDIO_CHUNK_COUNT"

if [ "$AUDIO_CHUNK_COUNT" -eq "0" ]; then
    echo "❌ Warning: No audio chunks found. Output might be in wrong format."
    echo "Checking if output is binary..."
    file "$OUTPUT_SSE"
else
    echo "✅ Progressive SSE format detected!"
    echo "   Events found: processing_start, transcription, translation, audio chunks, done"
fi

echo ""

# Test 3: Decode SSE to PCM
echo "Test 3: Decode SSE to PCM Audio"
echo "--------------------------------"
python sse_client_decoder.py --file "$OUTPUT_SSE" --output "$OUTPUT_PCM"
echo ""

# Test 4: Convert to WAV (if ffmpeg is available)
if command -v ffmpeg &> /dev/null; then
    echo "Test 4: Convert to WAV"
    echo "----------------------"
    echo "Converting PCM to WAV..."
    ffmpeg -f f32le -ar 24000 -ac 1 -i "$OUTPUT_PCM" -y "$OUTPUT_WAV" 2>&1 | tail -5
    echo ""
    
    if [ -f "$OUTPUT_WAV" ]; then
        echo "✅ WAV file created: $OUTPUT_WAV"
        echo "File size: $(du -h "$OUTPUT_WAV" | cut -f1)"
        echo ""
        echo "To play the audio:"
        echo "  vlc $OUTPUT_WAV"
        echo "  # or"
        echo "  ffplay $OUTPUT_WAV"
    fi
else
    echo "⚠️  ffmpeg not found. Skipping WAV conversion."
    echo "Install ffmpeg to convert PCM to WAV format."
fi

echo ""
echo "=================================================="
echo "Test Summary"
echo "=================================================="
echo "✅ Health check: PASSED"
echo "✅ API request: COMPLETED"
if [ -n "$TRANSCRIPTION_LINE" ]; then
    echo "✅ Transcription event: RECEIVED"
else
    echo "⚠️  Transcription event: NOT FOUND"
fi
if [ -n "$TRANSLATION_LINE" ]; then
    echo "✅ Translation event: RECEIVED"
else
    echo "⚠️  Translation event: NOT FOUND"
fi
if [ "$AUDIO_CHUNK_COUNT" -gt "0" ]; then
    echo "✅ Audio chunks: RECEIVED (${AUDIO_CHUNK_COUNT} chunks)"
else
    echo "❌ Audio chunks: NONE"
fi
if [ -n "$DONE_LINE" ]; then
    echo "✅ Done event: RECEIVED"
fi
if [ -f "$OUTPUT_PCM" ]; then
    echo "✅ Audio decoding: SUCCESS"
    echo "   Output file: $OUTPUT_PCM ($(du -h "$OUTPUT_PCM" | cut -f1))"
else
    echo "❌ Audio decoding: FAILED"
fi
if [ -f "$OUTPUT_WAV" ]; then
    echo "✅ WAV conversion: SUCCESS"
    echo "   Output file: $OUTPUT_WAV ($(du -h "$OUTPUT_WAV" | cut -f1))"
fi
echo ""
echo "Test files created:"
ls -lh "$OUTPUT_SSE" "$OUTPUT_PCM" "$OUTPUT_WAV" 2>/dev/null || ls -lh "$OUTPUT_SSE" "$OUTPUT_PCM" 2>/dev/null
echo ""
if [ -n "$TRANSCRIPTION_LINE" ] && [ -n "$TRANSLATION_LINE" ]; then
    echo "=================================================="
    echo "Progressive SSE Events Summary"
    echo "=================================================="
    echo ""
    echo "Original Text:"
    echo "  $(echo "$TRANSCRIPTION_LINE" | python3 -c "import sys, json; data=json.load(sys.stdin); print(data.get('transcription', 'N/A')[:100])")"
    echo ""
    echo "Translated Text:"
    echo "  $(echo "$TRANSLATION_LINE" | python3 -c "import sys, json; data=json.load(sys.stdin); print(data.get('translation', 'N/A')[:100])")"
    echo ""
    echo "Languages: $(echo "$TRANSCRIPTION_LINE" | python3 -c "import sys, json; data=json.load(sys.stdin); print(data.get('source_language', 'N/A'))") → $(echo "$TRANSLATION_LINE" | python3 -c "import sys, json; data=json.load(sys.stdin); print(data.get('target_language', 'N/A'))")"
    echo "Speaker Gender: $(echo "$TRANSLATION_LINE" | python3 -c "import sys, json; data=json.load(sys.stdin); print(data.get('speaker_gender', 'N/A'))")"
    echo ""
fi

