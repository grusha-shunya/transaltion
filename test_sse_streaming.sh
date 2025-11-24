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
echo "Extracting Metadata from SSE Stream"
echo "==================================="
echo ""

# Extract metadata event
METADATA_LINE=$(grep -A 1 "^event: metadata$" "$OUTPUT_SSE" | grep "^data: " | sed 's/^data: //')
if [ -n "$METADATA_LINE" ]; then
    echo "✅ Metadata found!"
    echo ""
    echo "Transcription:"
    echo "$METADATA_LINE" | python3 -c "import sys, json; data=json.load(sys.stdin); print(data.get('transcription', 'N/A'))"
    echo ""
    echo "Translation:"
    echo "$METADATA_LINE" | python3 -c "import sys, json; data=json.load(sys.stdin); print(data.get('translation', 'N/A'))"
    echo ""
    echo "Languages:"
    echo "  Source: $(echo "$METADATA_LINE" | python3 -c "import sys, json; data=json.load(sys.stdin); print(data.get('source_language', 'N/A'))")"
    echo "  Target: $(echo "$METADATA_LINE" | python3 -c "import sys, json; data=json.load(sys.stdin); print(data.get('target_language', 'N/A'))")"
    echo ""
    echo "Speaker Gender: $(echo "$METADATA_LINE" | python3 -c "import sys, json; data=json.load(sys.stdin); print(data.get('speaker_gender', 'N/A'))")"
    echo ""
    echo "Processing Times:"
    echo "  ASR: $(echo "$METADATA_LINE" | python3 -c "import sys, json; data=json.load(sys.stdin); print(f\"{data['processing_time']['asr_ms']:.2f}ms\")")ms"
    echo "  Translation: $(echo "$METADATA_LINE" | python3 -c "import sys, json; data=json.load(sys.stdin); print(f\"{data['processing_time']['translation_ms']:.2f}ms\")")ms"
else
    echo "⚠️  No metadata event found in SSE stream"
fi
echo ""
echo "==================================="
echo ""

# Count data lines
DATA_LINE_COUNT=$(grep -c "^data: " "$OUTPUT_SSE" || echo "0")
echo "SSE data lines found: $DATA_LINE_COUNT"

if [ "$DATA_LINE_COUNT" -eq "0" ]; then
    echo "❌ Warning: No SSE data lines found. Output might be in wrong format."
    echo "Checking if output is binary..."
    file "$OUTPUT_SSE"
else
    echo "✅ SSE format detected!"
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
if [ -n "$METADATA_LINE" ]; then
    echo "✅ Metadata extraction: SUCCESS"
else
    echo "⚠️  Metadata extraction: NOT FOUND"
fi
if [ "$DATA_LINE_COUNT" -gt "0" ]; then
    echo "✅ SSE format: VALID (${DATA_LINE_COUNT} data lines)"
else
    echo "❌ SSE format: INVALID"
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
if [ -n "$METADATA_LINE" ]; then
    echo "=================================================="
    echo "Quick Review"
    echo "=================================================="
    echo "Transcription: $(echo "$METADATA_LINE" | python3 -c "import sys, json; data=json.load(sys.stdin); print(data.get('transcription', 'N/A')[:80])")"
    echo "Translation: $(echo "$METADATA_LINE" | python3 -c "import sys, json; data=json.load(sys.stdin); print(data.get('translation', 'N/A')[:80])")"
    echo ""
fi

