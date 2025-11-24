#!/bin/bash
# Memory leak test script for Audio Translation API

echo "=================================================="
echo "Memory Leak Test - Audio Translation Pipeline"
echo "=================================================="
echo ""

# Check if API is running
if ! curl -s http://localhost:8000/health > /dev/null; then
    echo "❌ Error: API is not running. Start it with: python main.py"
    exit 1
fi

# Configuration
TEST_AUDIO="${1:-0024_001_telephone_11.wav}"
NUM_REQUESTS="${2:-50}"
DELAY_BETWEEN="${3:-0.5}"
MONITOR_INTERVAL=2

# Check if test audio exists
if [ ! -f "$TEST_AUDIO" ]; then
    echo "❌ Error: Test audio file not found: $TEST_AUDIO"
    echo "Usage: $0 [audio_file] [num_requests] [delay_seconds]"
    exit 1
fi

echo "Configuration:"
echo "  Test Audio: $TEST_AUDIO"
echo "  Number of Requests: $NUM_REQUESTS"
echo "  Delay Between Requests: ${DELAY_BETWEEN}s"
echo "  Monitor Interval: ${MONITOR_INTERVAL}s"
echo ""

# Get initial memory
echo "Getting initial memory usage..."
INITIAL_MEM=$(ps aux | grep "python.*main.py" | grep -v grep | awk '{print $6}')
echo "Initial Memory: ${INITIAL_MEM} KB"
echo ""

# Start memory monitor in background
echo "Starting memory monitor..."
(
    while true; do
        MEM=$(ps aux | grep "python.*main.py" | grep -v grep | awk '{print $6}')
        if [ -n "$MEM" ]; then
            echo "[$(date +%H:%M:%S)] Memory: ${MEM} KB ($(echo "scale=2; $MEM/1024" | bc) MB)"
        fi
        sleep $MONITOR_INTERVAL
    done
) &
MONITOR_PID=$!

# Function to cleanup on exit
cleanup() {
    echo ""
    echo "Cleaning up..."
    kill $MONITOR_PID 2>/dev/null
    wait $MONITOR_PID 2>/dev/null
}
trap cleanup EXIT

echo "Starting requests..."
echo "=================================================="

# Track statistics
SUCCESS_COUNT=0
FAIL_COUNT=0

# Send requests
for i in $(seq 1 $NUM_REQUESTS); do
    echo -n "Request $i/$NUM_REQUESTS: "
    
    START_TIME=$(date +%s%N)
    
    # Send request
    HTTP_STATUS=$(curl -s -o /dev/null -w "%{http_code}" \
        -X POST "http://localhost:8000/api/v1/translate-audio" \
        -F "audio=@${TEST_AUDIO}" \
        -F "source_lang=ja" \
        -F "target_lang=en" \
        -F "speaker_gender=female" \
        -F "stream=true")
    
    END_TIME=$(date +%s%N)
    DURATION=$((($END_TIME - $START_TIME) / 1000000))
    
    if [ "$HTTP_STATUS" = "200" ]; then
        echo "✅ OK (${DURATION}ms)"
        SUCCESS_COUNT=$((SUCCESS_COUNT + 1))
    else
        echo "❌ Failed (HTTP $HTTP_STATUS)"
        FAIL_COUNT=$((FAIL_COUNT + 1))
    fi
    
    # Check memory every 10 requests
    if [ $((i % 10)) -eq 0 ]; then
        CURRENT_MEM=$(ps aux | grep "python.*main.py" | grep -v grep | awk '{print $6}')
        if [ -n "$CURRENT_MEM" ]; then
            DIFF=$((CURRENT_MEM - INITIAL_MEM))
            echo "  📊 Memory after $i requests: ${CURRENT_MEM} KB (Δ: ${DIFF} KB)"
        fi
    fi
    
    # Delay between requests
    sleep $DELAY_BETWEEN
done

echo ""
echo "=================================================="
echo "Test Complete"
echo "=================================================="

# Get final memory
sleep 2  # Allow time for cleanup
FINAL_MEM=$(ps aux | grep "python.*main.py" | grep -v grep | awk '{print $6}')

if [ -n "$FINAL_MEM" ] && [ -n "$INITIAL_MEM" ]; then
    TOTAL_DIFF=$((FINAL_MEM - INITIAL_MEM))
    TOTAL_DIFF_MB=$(echo "scale=2; $TOTAL_DIFF/1024" | bc)
    
    echo ""
    echo "Results:"
    echo "  Successful Requests: $SUCCESS_COUNT/$NUM_REQUESTS"
    echo "  Failed Requests: $FAIL_COUNT/$NUM_REQUESTS"
    echo ""
    echo "Memory Analysis:"
    echo "  Initial Memory: ${INITIAL_MEM} KB ($(echo "scale=2; $INITIAL_MEM/1024" | bc) MB)"
    echo "  Final Memory: ${FINAL_MEM} KB ($(echo "scale=2; $FINAL_MEM/1024" | bc) MB)"
    echo "  Memory Growth: ${TOTAL_DIFF} KB (${TOTAL_DIFF_MB} MB)"
    echo "  Average per Request: $(echo "scale=2; $TOTAL_DIFF/$NUM_REQUESTS" | bc) KB"
    
    # Check for memory leak
    echo ""
    LEAK_THRESHOLD=100  # MB
    if [ $(echo "$TOTAL_DIFF_MB > $LEAK_THRESHOLD" | bc) -eq 1 ]; then
        echo "⚠️  WARNING: Significant memory growth detected (>${LEAK_THRESHOLD}MB)"
        echo "    This may indicate a memory leak!"
    elif [ $(echo "$TOTAL_DIFF_MB > 50" | bc) -eq 1 ]; then
        echo "⚠️  CAUTION: Moderate memory growth detected (>50MB)"
        echo "    Monitor for potential issues."
    else
        echo "✅ Memory usage appears stable (growth <50MB)"
    fi
else
    echo "❌ Could not measure memory usage"
fi

echo ""
echo "Recommendations:"
echo "  1. Run with more requests to confirm patterns: $0 $TEST_AUDIO 100"
echo "  2. Use larger audio files to test memory scaling"
echo "  3. Monitor API logs for garbage collection events"
echo "  4. Consider using memory profiling tools for detailed analysis"
echo ""

# Wait for 5 seconds to observe if memory decreases after GC
echo "Waiting 5 seconds for garbage collection..."
sleep 5

AFTER_GC_MEM=$(ps aux | grep "python.*main.py" | grep -v grep | awk '{print $6}')
if [ -n "$AFTER_GC_MEM" ] && [ -n "$FINAL_MEM" ]; then
    GC_DIFF=$((FINAL_MEM - AFTER_GC_MEM))
    echo "Memory after GC wait: ${AFTER_GC_MEM} KB (freed: ${GC_DIFF} KB)"
fi
