"""LLM processor service for generating summaries and sentiment analysis."""

import asyncio
from typing import Dict, Any, List, Optional
import time
import os
import sys
from datetime import datetime
import hashlib
import json

from loguru import logger
from services.groq_client import GroqLLMClient
from services.session_manager import SessionManager

# Create module logger
log = logger


class LLMProcessorService:
    """Service for processing conversations with LLM."""
    
    def __init__(
        self, 
        session_manager: SessionManager,
        groq_client: GroqLLMClient,
        processing_interval: int = 15
    ):
        """Initialize LLM processor service.
        
        Args:
            session_manager: Session manager instance
            groq_client: Groq LLM client instance
            processing_interval: Seconds between processing runs
        """
        self.session_manager = session_manager
        self.groq = groq_client
        self.processing_interval = processing_interval
        self.min_transcripts = 3  # Minimum transcripts needed
        self.session_inactive_timeout = 300  # 5 minutes of no new transcripts = inactive
        self._running = False
        self._last_processed_hash = {}  # Track hash of last processed transcripts per session
        self._last_process_time = {}  # Track last processing time per session
        self._last_activity_time = {}  # Track last time we saw new transcripts
        log.info(f"LLM processor initialized with interval={processing_interval}s, min_transcripts={self.min_transcripts}")
        
    async def start_processing(self):
        """Main processing loop."""
        self._running = True
        log.info("LLM processor service started")
        
        cleanup_counter = 0
        
        while self._running:
            try:
                # Get active sessions
                sessions = self.session_manager.redis_client.smembers("active_sessions")
                # log.debug(f"Processing {len(sessions)} active sessions")
                
                # Process each session
                for session_id in sessions:
                    try:
                        await self._process_session(session_id)
                    except Exception as e:
                        log.error(f"Error processing session {session_id}: {e}", exc_info=True)
                
                # Periodic cleanup of tracking dictionaries (every 20 iterations = 5 minutes)
                cleanup_counter += 1
                if cleanup_counter >= 20:
                    cleanup_counter = 0
                    await self._cleanup_tracking_data()
                        
            except Exception as e:
                log.error(f"LLM processing error: {e}", exc_info=True)
                
            # Wait before next processing cycle
            await asyncio.sleep(self.processing_interval)
            
    async def stop_processing(self):
        """Stop the processing loop."""
        self._running = False
        log.info("LLM processor service stopped")
            
    def _compute_transcripts_hash(self, transcripts: List[Dict]) -> str:
        """Compute a hash of transcripts to detect changes."""
        # Create a stable string representation of transcripts
        # Include speaker, text, and is_final status (ignore timestamps and IDs)
        transcript_data = []
        for t in transcripts:
            transcript_data.append({
                'speaker': t.get('speaker', ''),
                'text': t.get('text', ''),
                'is_final': t.get('is_final', False)
            })
        
        # Convert to JSON string for hashing
        transcript_str = json.dumps(transcript_data, sort_keys=True)
        
        # Return MD5 hash
        return hashlib.md5(transcript_str.encode()).hexdigest()
        
    async def _cleanup_inactive_session(self, session_id: str):
        """Clean up an inactive session."""
        try:
            # Remove from active sessions in Redis
            self.session_manager.redis_client.srem("active_sessions", session_id)
            log.info(f"Removed inactive session {session_id} from active sessions")
            
            # Clean up local tracking
            self._last_processed_hash.pop(session_id, None)
            self._last_process_time.pop(session_id, None)
            self._last_activity_time.pop(session_id, None)
            
        except Exception as e:
            log.error(f"Error cleaning up session {session_id}: {e}")
    
    async def _process_session(self, session_id: str):
        """Process a single session."""
        # log.debug(f"Checking session: {session_id}")
        
        # Get session transcripts
        transcripts = self.session_manager.get_transcriptions(session_id)
        
        if len(transcripts) < self.min_transcripts:
            # log.debug(f"Not enough transcripts for {session_id}: {len(transcripts)} < {self.min_transcripts}")
            return
            
        # Compute hash of current transcripts
        current_hash = self._compute_transcripts_hash(transcripts)
        
        # Check if transcripts have changed since last processing
        last_hash = self._last_processed_hash.get(session_id)
        last_time = self._last_process_time.get(session_id, 0)
        current_time = time.time()
        
        # Initialize or get last activity time
        if session_id not in self._last_activity_time:
            # First time seeing this session, initialize activity time
            self._last_activity_time[session_id] = current_time
        
        last_activity = self._last_activity_time.get(session_id, current_time)
        
        # Update activity time if content changed
        if last_hash != current_hash:
            self._last_activity_time[session_id] = current_time
            last_activity = current_time
        
        # Check if session has been inactive for too long
        time_since_activity = current_time - last_activity
        if time_since_activity > self.session_inactive_timeout:
            log.info(f"Session {session_id} has been inactive for {time_since_activity:.0f}s, cleaning up")
            await self._cleanup_inactive_session(session_id)
            return
        
        # Only process if:
        # 1. Never processed before (last_hash is None)
        # 2. Transcripts have changed (different hash)
        # 3. AND enough time has passed since last processing
        
        time_since_last = current_time - last_time
        
        if last_hash == current_hash:
            # log.debug(f"No new transcripts for {session_id} since last processing (hash unchanged)")
            return
            
        if time_since_last < self.processing_interval:
            # log.debug(f"Too soon to process {session_id} again ({time_since_last:.1f}s < {self.processing_interval}s)")
            return
        
        log.info(f"Processing session {session_id} - new transcripts detected (hash: {current_hash[:8]}...)")
            
        # Merge consecutive same-speaker transcripts
        merged_transcripts = self._merge_consecutive_transcripts(transcripts)
        
        # Generate all insights
        try:
            # Generate summaries for client and agent
            client_summary = await self.groq.generate_summary(merged_transcripts, "client")
            self.session_manager.store_insight(session_id, "client_summary", client_summary)
            
            agent_summary = await self.groq.generate_summary(merged_transcripts, "agent")
            self.session_manager.store_insight(session_id, "agent_summary", agent_summary)
            
            # Analyze sentiment for client and agent
            client_sentiment = await self.groq.analyze_sentiment(merged_transcripts, "client")
            self.session_manager.store_insight(session_id, "client_sentiment", client_sentiment)
            
            agent_sentiment = await self.groq.analyze_sentiment(merged_transcripts, "agent")
            self.session_manager.store_insight(session_id, "agent_sentiment", agent_sentiment)
            
            # Check if support ticket should be created
            ticket_intent = await self.groq.should_create_ticket(merged_transcripts)
            self.session_manager.store_insight(session_id, "ticket_intent", ticket_intent)
            
            # Generate full support ticket only if needed
            if ticket_intent.get("should_create", False):
                ticket = await self.groq.generate_ticket(merged_transcripts)
                self.session_manager.store_insight(session_id, "support_ticket", ticket)
            
            # Generate upselling products
            upselling = await self.groq.generate_upselling_products(merged_transcripts)
            self.session_manager.store_insight(session_id, "upselling_products", upselling)
            
            # Generate resolution steps analysis
            resolution_steps = await self.groq.extract_resolution_steps(merged_transcripts)
            self.session_manager.store_insight(session_id, "resolution_steps", resolution_steps)
            
            # Generate performance metrics (detailed)
            performance_metrics = await self.groq.analyze_agent_performance_detailed(merged_transcripts)
            self.session_manager.store_insight(session_id, "performance_metrics", performance_metrics)
            
            # Identify improvement areas
            improvement_areas = await self.groq.identify_improvement_areas(merged_transcripts, performance_metrics)
            self.session_manager.store_insight(session_id, "improvement_areas", improvement_areas)
            
            # Generate sentiment key moments (using client sentiment data)
            sentiment_key_moments = await self.groq.generate_sentiment_key_moments(
                merged_transcripts, 
                client_sentiment
            )
            self.session_manager.store_insight(session_id, "sentiment_key_moments", sentiment_key_moments)
            
            # Analyze customer feedback
            customer_feedback = await self.groq.analyze_customer_feedback(
                merged_transcripts,
                client_sentiment
            )
            self.session_manager.store_insight(session_id, "customer_feedback", customer_feedback)
            
            # Extract call highlights
            call_highlights = await self.groq.extract_call_highlights(merged_transcripts, performance_metrics)
            self.session_manager.store_insight(session_id, "call_highlights", call_highlights)
            
            # Generate ongoing summary
            ongoing_summary = await self.groq.generate_ongoing_summary(merged_transcripts)
            self.session_manager.store_insight(session_id, "ongoing_summary", ongoing_summary)
            
            # Analyze client intent
            client_intent = await self.groq.analyze_client_intent(merged_transcripts)
            self.session_manager.store_insight(session_id, "client_intent", client_intent)
            
            # Ensure insights key is persistent (no TTL)
            self.session_manager.persist_insights(session_id)
            
            # Update tracking after successful processing
            self._last_processed_hash[session_id] = current_hash
            self._last_process_time[session_id] = current_time
            
            log.info(f"Successfully processed session: {session_id} (stored hash: {current_hash[:8]}...)")
            
        except Exception as e:
            log.error(f"Error generating insights for session {session_id}: {e}", exc_info=True)
            # Don't update tracking on error, so we'll retry next time
            
    async def _cleanup_tracking_data(self):
        """Clean up tracking data for sessions that no longer exist."""
        try:
            active_sessions = self.session_manager.redis_client.smembers("active_sessions")
            active_set = set(active_sessions)
            
            # Clean up sessions that are no longer active
            for session_id in list(self._last_processed_hash.keys()):
                if session_id not in active_set:
                    log.info(f"Cleaning up tracking data for non-active session: {session_id}")
                    self._last_processed_hash.pop(session_id, None)
                    self._last_process_time.pop(session_id, None)
                    self._last_activity_time.pop(session_id, None)
                    
        except Exception as e:
            log.error(f"Error during tracking data cleanup: {e}")
            
    def _merge_consecutive_transcripts(self, transcripts: List[Dict]) -> List[Dict]:
        """Merge consecutive transcripts from the same speaker."""
        if not transcripts:
            return []
            
        merged = []
        current = None
        
        for transcript in transcripts:
            if current is None:
                # Start first group
                current = transcript.copy()
                current['text'] = transcript.get('text', '')
            elif current.get('speaker') == transcript.get('speaker'):
                # Same speaker, merge text
                current['text'] += ' ' + transcript.get('text', '')
                # Update end timestamp if available, otherwise just keep going
                if 'timestamp' in transcript:
                    current['timestamp'] = transcript.get('timestamp')
                if 'unix_timestamp' in transcript:
                    current['unix_timestamp'] = transcript.get('unix_timestamp')
            else:
                # Different speaker, save current and start new
                merged.append(current)
                current = transcript.copy()
                current['text'] = transcript.get('text', '')
        
        # Don't forget the last group
        if current:
            merged.append(current)
            
        return merged
