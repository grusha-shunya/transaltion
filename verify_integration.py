"""Verification script for Redis and LLM integration."""

import asyncio
import os
import sys
import time
import json
import redis
from datetime import datetime

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from services.session_manager import SessionManager
from services.groq_client import GroqLLMClient
from services.llm_processor import LLMProcessorService

# Mock config
os.environ["GROQ_API_KEY"] = "dummy_key" # We won't actually call Groq in this test unless we have a real key
os.environ["REDIS_URL"] = "rediss://default:AZGeAAIncDI5YzA2MGIzY2RmZmU0OWYwOTMyOGUwMGExNGQ5MDhhMXAyMzcyNzg@certain-cattle-37278.upstash.io:6379"

async def test_redis_integration():
    print("Testing Redis Integration...")
    try:
        session_mgr = SessionManager()
        session_id = f"test-session-{int(time.time())}"
        
        # 1. Create Session
        print(f"Creating session {session_id}...")
        session_mgr.create_session(
            session_id=session_id,
            agent_name="Test Agent",
            client_name="Test Client",
            task="translate",
            target_language="ja"
        )
        
        # Verify session in Redis
        session_data = session_mgr.get_session(session_id)
        if not session_data:
            print("❌ Failed to get session data")
            return
            
        if session_data.get("company") != "Rakuten":
            print(f"❌ Company field missing or incorrect: {session_data.get('company')}")
            return
            
        print("✅ Session created successfully with company=Rakuten")
        
        # 2. Add Transcription
        print("Adding transcriptions...")
        session_mgr.add_transcription(
            session_id=session_id,
            speaker="client",
            text="Hello, I have a problem with my order.",
            translated_text="こんにちは、注文に問題があります。",
            language="en"
        )
        session_mgr.add_transcription(
            session_id=session_id,
            speaker="agent",
            text="I can help you with that. What is your order number?",
            translated_text="お手伝いします。注文番号は何ですか？",
            language="en"
        )
        session_mgr.add_transcription(
            session_id=session_id,
            speaker="client",
            text="It is 12345.",
            translated_text="12345です。",
            language="en"
        )
        
        # Verify transcriptions
        transcripts = session_mgr.get_transcriptions(session_id)
        if len(transcripts) != 3:
            print(f"❌ Expected 3 transcriptions, got {len(transcripts)}")
            return
            
        print(f"✅ Added {len(transcripts)} transcriptions successfully")
        
        # 3. Test LLM Processor (Mocked)
        print("Testing LLM Processor (Mocked)...")
        
        # Mock Groq client to avoid API calls and just return dummy data
        class MockGroqClient(GroqLLMClient):
            async def generate_summary(self, transcripts, role):
                return {"key_points": ["Order issue"], "pain_points": [], "action_items": []}
            async def analyze_sentiment(self, transcripts, role, num_segments=5):
                return {"average": 4.5, "scores": [4, 5], "trend": "stable"}
            async def should_create_ticket(self, transcripts):
                return {"should_create": False}
            async def generate_upselling_products(self, transcripts):
                return {}
            async def extract_resolution_steps(self, transcripts):
                return {}
            async def analyze_agent_performance_detailed(self, transcripts, sop_data=None):
                return {}
            async def identify_improvement_areas(self, transcripts, performance_data=None, sop_data=None):
                return {}
            async def generate_sentiment_key_moments(self, transcripts, sentiment_timeline):
                return []
            async def analyze_customer_feedback(self, transcripts, sentiment_data):
                return {}
            async def extract_call_highlights(self, transcripts, performance_data=None):
                return {}
            async def generate_ongoing_summary(self, transcripts):
                return "Ongoing summary..."
            async def analyze_client_intent(self, transcripts):
                return {}
                
        mock_groq = MockGroqClient()
        llm_processor = LLMProcessorService(session_mgr, mock_groq, processing_interval=1)
        
        # Run one processing cycle
        await llm_processor._process_session(session_id)
        
        # Verify insights in Redis
        # We need to check if keys exist. Since we don't have a direct method to get all insights in session_mgr,
        # we'll use the redis client directly or check specific keys we know should exist.
        
        insight_key = f"insights:{session_id}:client_summary"
        if session_mgr.redis_client.exists(insight_key):
            print("✅ Insights stored in Redis successfully")
            data = session_mgr.redis_client.get(insight_key)
            print(f"   Sample insight (client_summary): {data}")
        else:
            print("❌ Failed to store insights in Redis")
            
        print("\n🎉 Verification Complete!")
        
    except Exception as e:
        print(f"❌ Error during verification: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_redis_integration())
