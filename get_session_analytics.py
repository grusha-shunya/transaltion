"""Script to retrieve LLM analytics for a specific session from Redis."""

import json
import os
import sys
import redis
from typing import Dict, Any, Optional
from datetime import datetime

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class SessionAnalyticsRetriever:
    """Retrieves analytics/insights for a session from Redis."""
    
    # List of insight types that LLM processor stores
    INSIGHT_TYPES = [
        "client_summary",
        "agent_summary",
        "client_sentiment",
        "agent_sentiment",
        "ticket_intent",
        "support_ticket",
        "upselling_products",
        "resolution_steps",
        "performance_metrics",
        "improvement_areas",
        "sentiment_key_moments",
        "customer_feedback",
        "call_highlights",
        "ongoing_summary",
        "client_intent"
    ]
    
    def __init__(self, redis_url: str = None):
        """
        Initialize Redis connection.
        
        Args:
            redis_url: Redis URL (supports redis:// and rediss:// for TLS)
        """
        # Use provided URL or config, or default to Upstash
        if redis_url is None:
            # Try to get from environment variable first
            redis_url = os.getenv("REDIS_URL")
            if not redis_url:
                # Fallback to default Upstash URL
                redis_url = "rediss://default:AZGeAAIncDI5YzA2MGIzY2RmZmU0OWYwOTMyOGUwMGExNGQ5MDhhMXAyMzcyNzg@certain-cattle-37278.upstash.io:6379"
        
        try:
            # redis-py automatically handles TLS when using rediss:// protocol
            self.redis_client = redis.from_url(
                redis_url,
                decode_responses=True
            )
            print(f"✓ Connected to Redis: {redis_url.split('@')[1] if '@' in redis_url else 'configured URL'}")
            
        except Exception as e:
            print(f"❌ Failed to create Redis client: {e}")
            raise
        
        # Test Redis connection
        try:
            self.redis_client.ping()
            print("✓ Redis connection verified\n")
        except redis.ConnectionError as e:
            print(f"❌ Failed to connect to Redis: {e}")
            raise
    
    def get_session_info(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get basic session information."""
        session_key = f"session:{session_id}"
        session_data = self.redis_client.hgetall(session_key)
        
        if not session_data:
            return None
        
        # Convert values back to appropriate types
        if "transcription_count" in session_data:
            session_data["transcription_count"] = int(session_data["transcription_count"])
        
        if "agent_connected" in session_data:
            session_data["agent_connected"] = session_data["agent_connected"] == "True"
            
        if "client_connected" in session_data:
            session_data["client_connected"] = session_data["client_connected"] == "True"
        # Get TTL for session key (seconds). -1 = no expiry, -2 = key does not exist
        try:
            ttl = self.redis_client.ttl(session_key)
        except Exception:
            ttl = None

        session_data["ttl_seconds"] = ttl

        return session_data
    
    def get_insight(self, session_id: str, insight_type: str) -> Optional[Any]:
        """Get a specific insight for a session."""
        # Insights are stored as fields in the Redis hash `llm_insights:{session_id}`
        insights_key = f"llm_insights:{session_id}"

        try:
            # Get TTL for the insights hash key
            try:
                ttl = self.redis_client.ttl(insights_key)
            except Exception:
                ttl = None

            data = self.redis_client.hget(insights_key, insight_type)
            if not data:
                return None

            parsed = json.loads(data)
            # Return both the parsed value and the key TTL so callers can surface expiration
            return {"value": parsed, "ttl_seconds": ttl}

        except json.JSONDecodeError as e:
            print(f"⚠️  Error decoding insight {insight_type}: {e}")
            return None
        except Exception as e:
            print(f"⚠️  Error retrieving insight {insight_type}: {e}")
            return None
    
    def get_all_analytics(self, session_id: str) -> Dict[str, Any]:
        """Get all analytics/insights for a session."""
        analytics = {
            "session_id": session_id,
            "session_info": None,
            "insights": {},
            "transcription_count": 0
        }
        
        # Get session metadata
        session_info = self.get_session_info(session_id)
        if session_info:
            analytics["session_info"] = session_info
            analytics["transcription_count"] = session_info.get("transcription_count", 0)
        else:
            print(f"⚠️  Session {session_id} not found in Redis")
            return analytics

        # Get TTL for transcriptions list key (if any)
        try:
            transcription_ttl = self.redis_client.ttl(f"transcriptions:{session_id}")
        except Exception:
            transcription_ttl = None

        analytics["transcriptions_ttl_seconds"] = transcription_ttl
        
        # Get all insights
        found_insights = 0
        for insight_type in self.INSIGHT_TYPES:
            insight_data = self.get_insight(session_id, insight_type)
            if insight_data is not None:
                analytics["insights"][insight_type] = insight_data
                found_insights += 1
        
        analytics["insights_count"] = found_insights
        return analytics
    
    def print_analytics(self, session_id: str, pretty: bool = True):
        """Print analytics for a session in a readable format."""
        analytics = self.get_all_analytics(session_id)
        
        print("=" * 80)
        print(f"ANALYTICS FOR SESSION: {session_id}")
        print("=" * 80)
        print()
        
        # Print session info
        if analytics["session_info"]:
            session_info = analytics["session_info"]
            print("📋 SESSION INFORMATION")
            print("-" * 80)
            print(f"  Session ID:     {session_info.get('session_id', 'N/A')}")
            print(f"  Agent Name:     {session_info.get('agent_name', 'N/A')}")
            print(f"  Client Name:    {session_info.get('client_name', 'N/A')}")
            print(f"  Company:        {session_info.get('company', 'N/A')}")
            print(f"  Language:       {session_info.get('language', 'N/A')}")
            print(f"  Target Language: {session_info.get('target_language', 'N/A')}")
            print(f"  Task:           {session_info.get('task', 'N/A')}")
            print(f"  Status:         {session_info.get('status', 'N/A')}")
            print(f"  Created At:     {session_info.get('created_at', 'N/A')}")
            print(f"  Transcription Count: {analytics['transcription_count']}")
            # Show TTL for session key if available
            session_ttl = session_info.get('ttl_seconds', None)
            print(f"  Session TTL (seconds): {session_ttl}")
            # Show TTL for transcriptions list
            print(f"  Transcriptions TTL (seconds): {analytics.get('transcriptions_ttl_seconds', 'N/A')}")
            print(f"  Agent Connected: {session_info.get('agent_connected', False)}")
            print(f"  Client Connected: {session_info.get('client_connected', False)}")
            print()
        else:
            print("⚠️  No session information found")
            print()
        
        # Print insights
        if analytics["insights"]:
            print(f"🤖 LLM PROCESSED INSIGHTS ({analytics['insights_count']} found)")
            print("-" * 80)
            print()

            for insight_type, insight_data in analytics["insights"].items():
                print(f"📊 {insight_type.upper().replace('_', ' ')}")
                print("-" * 40)
                # Insight data may be returned as {"value": <parsed>, "ttl_seconds": <int>}.
                ttl = None
                payload = insight_data
                if isinstance(insight_data, dict) and "value" in insight_data:
                    payload = insight_data.get("value")
                    ttl = insight_data.get("ttl_seconds")

                if pretty:
                    print(json.dumps(payload, indent=2, ensure_ascii=False))
                else:
                    print(json.dumps(payload, ensure_ascii=False))

                if ttl is not None:
                    print(f"  TTL (seconds): {ttl}")
                print()
        else:
            print("⚠️  No LLM insights found for this session")
            print("   This could mean:")
            print("   - The session hasn't been processed by LLM yet")
            print("   - The session has less than 3 transcriptions (minimum required)")
            print("   - The LLM processor hasn't run for this session")
            print()
        
        print("=" * 80)
        
        return analytics


def main():
    """Main function to retrieve analytics for session test_123."""
    session_id = "1764838610283-havfy9kb1v9"
    
    try:
        retriever = SessionAnalyticsRetriever()
        analytics = retriever.print_analytics(session_id, pretty=True)
        
        # Also return as JSON for programmatic use
        print("\n📄 JSON Output (for programmatic use):")
        print("-" * 80)
        print(json.dumps(analytics, indent=2, ensure_ascii=False, default=str))
        
        # Save analytics in a session JSON file
        out_filename = f"session_{session_id}.json"
        with open(out_filename, "w", encoding="utf-8") as f:
            json.dump(analytics, f, indent=2, ensure_ascii=False, default=str)
        print(f"\n💾 Saved analytics to {out_filename}")
    except Exception as e:
        print(f"❌ Error retrieving analytics: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()

