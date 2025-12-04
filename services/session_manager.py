"""Session Manager for ASR-Translation-TTS."""

import json
import time
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
import redis
from loguru import logger
from utils.config import get_config

class SessionManager:
    """Manages transcription sessions with Redis storage."""
    
    def __init__(self, redis_url: str = None):
        """
        Initialize Session Manager with Redis.
        
        Args:
            redis_url: Redis URL (supports redis:// and rediss:// for TLS)
        """
        self.config = get_config()
        
        # Use provided URL or config, or default to Upstash
        if redis_url is None:
            redis_url = self.config.get("redis.url", "rediss://default:AZGeAAIncDI5YzA2MGIzY2RmZmU0OWYwOTMyOGUwMGExNGQ5MDhhMXAyMzcyNzg@certain-cattle-37278.upstash.io:6379")
        
        try:
            # redis-py automatically handles TLS when using rediss:// protocol
            self.redis_client = redis.from_url(
                redis_url,
                decode_responses=True
            )
            logger.info(f"Connecting to Redis: {redis_url.split('@')[1] if '@' in redis_url else 'configured URL'}")
            
        except Exception as e:
            logger.error(f"Failed to create Redis client: {e}")
            raise
        
        # Test Redis connection
        try:
            self.redis_client.ping()
            logger.info("✓ Successfully connected to Redis")
        except redis.ConnectionError as e:
            logger.error(f"Failed to connect to Redis: {e}")
            raise
        
        # Transcription expiry time (0 -> forever)
        self.transcription_ttl = 0
        
    def create_session(self, session_id: str = None, agent_name: str = "Unknown Agent", client_name: str = "Unknown Client", language: str = "en", task: str = "transcribe", target_language: str = "en") -> str:
        """Create a new transcription session."""
        if not session_id:
            session_id = str(uuid.uuid4())
        
        # Check if session already exists
        if self.redis_client.exists(f"session:{session_id}"):
            return session_id

        session_data = {
            "session_id": session_id,
            "agent_name": agent_name,
            "client_name": client_name,
            "company": "Rakuten",  # Added as per requirement
            "language": language,
            "task": task,
            "target_language": target_language,
            "created_at": datetime.utcnow().isoformat(),
            "status": "active",
            "agent_connected": "False",
            "client_connected": "False",
            "transcription_count": "0"
        }
        
        # Store session metadata
        session_key = f"session:{session_id}"
        self.redis_client.hset(session_key, mapping=session_data)
        # TTL for session details is forever (or until manually cleaned), but let's keep it consistent with requirement "forever for each except the trancriptions"
        
        # Create transcriptions list for this session
        transcription_key = f"transcriptions:{session_id}"
        if self.transcription_ttl > 0:
            self.redis_client.expire(transcription_key, self.transcription_ttl)
        else:
            self.redis_client.persist(transcription_key)
        
        # Add to active sessions list
        self.redis_client.sadd("active_sessions", session_id)
        
        logger.info(f"Created session {session_id} for company Rakuten")
        return session_id
    
    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        """Get session metadata."""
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
        
        return session_data
    
    def add_transcription(
        self,
        session_id: str,
        speaker: str,  # "agent" or "client"
        text: str,
        translated_text: str = None,
        is_final: bool = True,
        confidence: float = 0.0,
        language: str = "en"
    ) -> bool:
        """Add a transcription to the session."""
        transcription_key = f"transcriptions:{session_id}"
        
        # Check if session exists, if not create it (auto-creation logic handled in endpoint, but safety check here)
        if not self.redis_client.exists(f"session:{session_id}"):
            logger.warning(f"Attempted to add transcription to non-existent session {session_id}")
            return False
        
        transcription = {
            "id": str(uuid.uuid4()),
            "session_id": session_id,
            "speaker": speaker,
            "text": text,
            "translated_text": translated_text,
            "is_final": is_final,
            "confidence": confidence,
            "language": language,
            "timestamp": datetime.utcnow().isoformat(),
            "unix_timestamp": time.time()
        }
        
        # Add to transcriptions list
        self.redis_client.lpush(transcription_key, json.dumps(transcription))
        
        # Refresh expiry for transcriptions
        if self.transcription_ttl > 0:
            self.redis_client.expire(transcription_key, self.transcription_ttl)
        else:
            self.redis_client.persist(transcription_key)
        
        # Update transcription count
        self.redis_client.hincrby(f"session:{session_id}", "transcription_count", 1)
        
        logger.debug(f"Added transcription to session {session_id}: {speaker}: {text[:50]}...")
        return True
    
    def get_transcriptions(
        self,
        session_id: str,
        limit: int = 100,
        offset: int = 0
    ) -> List[Dict[str, Any]]:
        """Get transcriptions for a session."""
        transcription_key = f"transcriptions:{session_id}"
        
        # Get transcriptions (Redis LPUSH stores newest first, so we reverse)
        transcription_strings = self.redis_client.lrange(
            transcription_key, 
            offset, 
            offset + limit - 1 if limit > 0 else -1
        )
        
        transcriptions = []
        for trans_str in reversed(transcription_strings):  # Reverse to get chronological order
            try:
                transcription = json.loads(trans_str)
                transcriptions.append(transcription)
            except json.JSONDecodeError:
                logger.error(f"Failed to decode transcription: {trans_str}")
        
        return transcriptions

    def store_insight(self, session_id: str, insight_type: str, data: Any):
        """Store generated insight in Redis as part of a hash.
        
        Args:
            session_id: Session ID
            insight_type: Type of insight (e.g., 'agent_summary', 'client_sentiment')
            data: Insight data to store
        """
        insights_key = f"llm_insights:{session_id}"
        
        # Store insight as a field in the hash
        if data:  # Only store non-None insights
            self.redis_client.hset(insights_key, insight_type, json.dumps(data, ensure_ascii=False))
            
            # Ensure no expiry - insights stored forever
            self.redis_client.persist(insights_key)
            logger.debug(f"Stored insight '{insight_type}' in Redis key: {insights_key}")
        else:
            logger.warning(f"No data to store for insight '{insight_type}' in session {session_id}")
    
    def store_insights(self, session_id: str, insights: Dict[str, Any]):
        """Store multiple insights at once in Redis hash.
        
        Args:
            session_id: Session ID
            insights: Dictionary of insights where keys are insight types and values are insight data
        """
        insights_key = f"llm_insights:{session_id}"
        
        # Convert each insight to JSON and store in Redis hash
        redis_data = {}
        for insight_name, insight_data in insights.items():
            if insight_data:  # Only store non-None insights
                redis_data[insight_name] = json.dumps(insight_data, ensure_ascii=False)
        
        if redis_data:
            # Store in Redis as hash
            self.redis_client.hset(insights_key, mapping=redis_data)
            
            # Ensure no expiry - insights stored forever
            self.redis_client.persist(insights_key)
            logger.debug(f"Stored {len(redis_data)} insights in Redis key: {insights_key}")
        else:
            logger.warning(f"No insights to store for session {session_id}")
    
    def get_insights(self, session_id: str) -> Dict[str, Any]:
        """Get all stored insights for a session.
        
        Args:
            session_id: Session ID
            
        Returns:
            Dictionary of insights where keys are insight types and values are parsed insight data
        """
        insights_key = f"llm_insights:{session_id}"
        insights_data = self.redis_client.hgetall(insights_key)
        
        if not insights_data:
            return {}
        
        # Parse JSON strings back to dictionaries
        parsed_insights = {}
        for insight_type, insight_json in insights_data.items():
            try:
                parsed_insights[insight_type] = json.loads(insight_json)
            except json.JSONDecodeError:
                logger.error(f"Failed to decode insight '{insight_type}' for session {session_id}")
        
        return parsed_insights
    
    def persist_insights(self, session_id: str):
        """Ensure insights hash key has no expiry (persistent).
        
        Call this after all insights have been stored to guarantee persistence.
        
        Args:
            session_id: Session ID
        """
        insights_key = f"llm_insights:{session_id}"
        try:
            self.redis_client.persist(insights_key)
            logger.debug(f"Persisted insights key: {insights_key}")
        except Exception as e:
            logger.error(f"Failed to persist insights key {insights_key}: {e}")
    
    def get_insight(self, session_id: str, insight_type: str) -> Optional[Any]:
        """Get a specific insight for a session.
        
        Args:
            session_id: Session ID
            insight_type: Type of insight to retrieve
            
        Returns:
            Parsed insight data or None if not found
        """
        insights_key = f"llm_insights:{session_id}"
        insight_json = self.redis_client.hget(insights_key, insight_type)
        
        if not insight_json:
            return None
        
        try:
            return json.loads(insight_json)
        except json.JSONDecodeError:
            logger.error(f"Failed to decode insight '{insight_type}' for session {session_id}")
            return None
