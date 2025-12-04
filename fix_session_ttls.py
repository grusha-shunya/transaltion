"""Script to fix TTL for all sessions and their insights in Redis."""

import json
import os
import sys
import redis
from typing import Dict, List, Tuple
from datetime import datetime

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


class SessionTTLFixer:
    """Fixes TTL for all sessions and their insights in Redis."""
    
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
    
    def get_all_sessions(self) -> List[str]:
        """Get all active session IDs."""
        try:
            sessions = self.redis_client.smembers("active_sessions")
            return list(sessions)
        except Exception as e:
            print(f"❌ Error fetching active sessions: {e}")
            return []
    
    def fix_session_ttl(self, session_id: str) -> Tuple[bool, Dict[str, any]]:
        """
        Fix TTL for a session and its related keys.
        
        Args:
            session_id: Session ID to fix
            
        Returns:
            Tuple of (success, details_dict)
        """
        details = {
            "session_id": session_id,
            "session_key_fixed": False,
            "transcriptions_key_fixed": False,
            "insights_key_fixed": False,
            "errors": []
        }
        
        try:
            # 1. Fix session:{session_id} key
            session_key = f"session:{session_id}"
            if self.redis_client.exists(session_key):
                ttl = self.redis_client.ttl(session_key)
                if ttl != -1:  # -1 = no expiry, -2 = key doesn't exist
                    self.redis_client.persist(session_key)
                    details["session_key_fixed"] = True
                    print(f"  ✓ Fixed session key TTL (was {ttl}s)")
                else:
                    print(f"  ✓ Session key already persistent")
            else:
                details["errors"].append(f"Session key '{session_key}' does not exist")
            
            # 2. Fix transcriptions:{session_id} key
            transcriptions_key = f"transcriptions:{session_id}"
            if self.redis_client.exists(transcriptions_key):
                ttl = self.redis_client.ttl(transcriptions_key)
                if ttl != -1:
                    self.redis_client.persist(transcriptions_key)
                    details["transcriptions_key_fixed"] = True
                    print(f"  ✓ Fixed transcriptions key TTL (was {ttl}s)")
                else:
                    print(f"  ✓ Transcriptions key already persistent")
            else:
                print(f"  ℹ  Transcriptions key does not exist (may be normal)")
            
            # 3. Fix llm_insights:{session_id} key
            insights_key = f"llm_insights:{session_id}"
            if self.redis_client.exists(insights_key):
                ttl = self.redis_client.ttl(insights_key)
                if ttl != -1:
                    self.redis_client.persist(insights_key)
                    details["insights_key_fixed"] = True
                    print(f"  ✓ Fixed insights key TTL (was {ttl}s)")
                else:
                    print(f"  ✓ Insights key already persistent")
            else:
                print(f"  ℹ  Insights key does not exist (no insights yet)")
            
            return True, details
            
        except Exception as e:
            details["errors"].append(str(e))
            print(f"  ❌ Error fixing TTL: {e}")
            return False, details
    
    def fix_all_sessions(self) -> Dict:
        """
        Fix TTL for all sessions and their related keys.
        
        Returns:
            Dictionary with summary of fixes applied
        """
        print("=" * 80)
        print("FIXING SESSION TTLs")
        print("=" * 80)
        print()
        
        # Get all sessions from active_sessions
        sessions = self.get_all_sessions()
        
        # Also scan for all llm_insights:* keys to catch sessions not in active_sessions
        try:
            insights_keys = self.redis_client.keys("llm_insights:*")
            insights_sessions = set(key.replace("llm_insights:", "") for key in insights_keys)
            sessions = list(set(sessions) | insights_sessions)  # Union of both sets
        except Exception as e:
            print(f"⚠️  Could not scan for insights keys: {e}\n")
        
        print(f"Found {len(sessions)} session(s) (from active_sessions + insights scan)\n")
        
        if not sessions:
            print("⚠️  No active sessions found")
            return {
                "total_sessions": 0,
                "successful": 0,
                "failed": 0,
                "session_details": []
            }
        
        summary = {
            "total_sessions": len(sessions),
            "successful": 0,
            "failed": 0,
            "session_details": [],
            "keys_fixed": {
                "session_keys": 0,
                "transcriptions_keys": 0,
                "insights_keys": 0
            }
        }
        
        # Process each session
        for i, session_id in enumerate(sessions, 1):
            print(f"[{i}/{len(sessions)}] Processing session: {session_id}")
            
            success, details = self.fix_session_ttl(session_id)
            
            if success:
                summary["successful"] += 1
                if details["session_key_fixed"]:
                    summary["keys_fixed"]["session_keys"] += 1
                if details["transcriptions_key_fixed"]:
                    summary["keys_fixed"]["transcriptions_keys"] += 1
                if details["insights_key_fixed"]:
                    summary["keys_fixed"]["insights_keys"] += 1
            else:
                summary["failed"] += 1
            
            summary["session_details"].append(details)
            print()
        
        # Print summary
        print("=" * 80)
        print("SUMMARY")
        print("=" * 80)
        print(f"Total sessions: {summary['total_sessions']}")
        print(f"Successfully processed: {summary['successful']}")
        print(f"Failed: {summary['failed']}")
        print()
        print("Keys Fixed:")
        print(f"  Session keys: {summary['keys_fixed']['session_keys']}")
        print(f"  Transcriptions keys: {summary['keys_fixed']['transcriptions_keys']}")
        print(f"  Insights keys: {summary['keys_fixed']['insights_keys']}")
        print()
        
        # Show any errors
        errors = [d for d in summary["session_details"] if d["errors"]]
        if errors:
            print("⚠️  Errors encountered:")
            for error_detail in errors:
                for error in error_detail["errors"]:
                    print(f"  - Session {error_detail['session_id']}: {error}")
            print()
        
        print("=" * 80)
        
        return summary
    
    def save_summary(self, summary: Dict, filename: str = None):
        """Save summary to a JSON file."""
        if filename is None:
            timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
            filename = f"ttl_fix_summary_{timestamp}.json"
        
        try:
            with open(filename, "w", encoding="utf-8") as f:
                json.dump(summary, f, indent=2, ensure_ascii=False, default=str)
            print(f"💾 Summary saved to {filename}")
        except Exception as e:
            print(f"❌ Error saving summary: {e}")


def main():
    """Main function to fix TTLs for all sessions."""
    try:
        fixer = SessionTTLFixer()
        summary = fixer.fix_all_sessions()
        
        # Save summary
        fixer.save_summary(summary)
        
        return 0 if summary["failed"] == 0 else 1
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
