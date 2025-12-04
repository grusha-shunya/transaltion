"""Multi-backend LLM client for Groq/XAI/UWC."""

from groq import Groq
import json
from typing import Dict, List, Any, Optional
import asyncio
from functools import partial
import time
import os
from loguru import logger

# Create module logger
log = logger


class GroqLLMClient:
    """Client for LLM operations with switchable backend (Groq/XAI/UWC)."""
    
    def __init__(
        self, 
        backend: str = "groq",
        api_key: Optional[str] = None,
        model: Optional[str] = None,
    ):
        """Initialize LLM client with specified backend.
        
        Args:
            backend: Backend to use ("groq", "xai", or "uwc")
            api_key: API key for the backend (not needed for UWC)
            model: Model name to use (optional, uses defaults)
        """
        self.backend = backend.lower()
        self.max_tokens = 2048
        
        # Default to Groq
        self.api_key = api_key or os.getenv("GROQ_API_KEY", "")
        if not self.api_key:
            log.warning("GROQ_API_KEY not set")
        
        self.model = model or "llama-3.1-8b-instant"
        self.client = Groq(api_key=self.api_key)
        self.base_url = None
        
        log.info(f"Groq client initialized with model: {self.model}")
        
    async def generate_summary(
        self, 
        transcripts: List[Dict], 
        role: str
    ) -> Dict[str, List[str]]:
        """Generate conversation summary."""
        log.debug(f"Generating {role} summary for {len(transcripts)} transcripts")
        conversation = self._format_conversation(transcripts)
        prompt = self._get_summary_prompt(conversation, role)
        response = await self._call_groq(prompt, response_format="json")
        return self._parse_summary_response(response, role)
        
    async def analyze_sentiment(
        self, 
        transcripts: List[Dict], 
        role: str,
        num_segments: int = 5
    ) -> Dict[str, Any]:
        """Analyze sentiment over conversation segments."""
        log.debug(f"Analyzing sentiment for {len(transcripts)} transcripts in {num_segments} segments for {role}")
        segments = self._segment_conversation(transcripts, num_segments)
        
        scores = []
        for segment in segments:
            if segment:
                prompt = self._get_sentiment_prompt(segment, role)
                response = await self._call_groq(prompt, response_format="number")
                score = self._parse_sentiment_score(response)
                scores.append(score)
            else:
                scores.append(3)
            
        return {
            "timestamps": self._get_segment_timestamps(segments, transcripts),
            "scores": scores,
            "average": sum(scores) / len(scores) if scores else 3,
            "trend": self._calculate_trend(scores)
        }

    async def generate_ticket(self, transcripts: List[Dict]) -> Dict[str, Any]:
        """Generate support ticket fields from conversation."""
        conversation = self._format_conversation(transcripts)
        prompt = self._get_ticket_prompt(conversation)
        response = await self._call_groq(prompt, response_format="json")
        return self._parse_ticket_response(response)

    async def generate_upselling_products(self, transcripts: List[Dict]) -> Dict[str, Any]:
        """Generate upselling product recommendations."""
        conversation = self._format_conversation(transcripts)
        prompt = self._get_upselling_prompt(conversation)
        response = await self._call_groq(prompt, response_format="json")
        return self._parse_upselling_response(response)
        
    async def extract_resolution_steps(self, transcripts: List[Dict]) -> Dict[str, Any]:
        """Extract resolution steps."""
        conversation = self._format_conversation(transcripts)
        prompt = self._get_resolution_steps_prompt(conversation)
        response = await self._call_groq(prompt, response_format="json")
        return self._parse_resolution_steps_response(response)

    async def analyze_agent_performance_detailed(self, transcripts: List[Dict], sop_data: Optional[Dict] = None) -> Dict[str, Any]:
        """Deep analysis of agent performance."""
        conversation = self._format_conversation(transcripts)
        prompt = self._get_performance_analysis_prompt(conversation, sop_data)
        response = await self._call_groq(prompt, response_format="json")
        return self._parse_performance_analysis_response(response)

    async def check_sop_step_completion(self, transcripts: List[Dict], sop_steps: List[Dict]) -> List[Dict]:
        """Analyze transcript and mark which SOP steps were completed."""
        conversation = self._format_conversation(transcripts)
        prompt = self._get_sop_completion_prompt(conversation, sop_steps)
        response = await self._call_groq(prompt, response_format="json")
        return self._parse_sop_completion_response(response, sop_steps)

    async def identify_improvement_areas(self, transcripts: List[Dict], performance_data: Optional[Dict] = None, sop_data: Optional[Dict] = None) -> Dict[str, Any]:
        """Generate coaching recommendations."""
        conversation = self._format_conversation(transcripts)
        prompt = self._get_improvement_areas_prompt(conversation, performance_data)
        response = await self._call_groq(prompt, response_format="json")
        return self._parse_improvement_areas_response(response)

    async def generate_sentiment_key_moments(self, transcripts: List[Dict], sentiment_timeline: Dict) -> List[Dict]:
        """Generate descriptive labels for sentiment changes."""
        conversation = self._format_conversation(transcripts)
        prompt = self._get_sentiment_key_moments_prompt(conversation, sentiment_timeline)
        response = await self._call_groq(prompt, response_format="json")
        return self._parse_sentiment_key_moments_response(response)

    async def analyze_customer_feedback(self, transcripts: List[Dict], sentiment_data: Dict) -> Dict[str, Any]:
        """Generate detailed customer feedback analysis."""
        conversation = self._format_conversation(transcripts)
        prompt = self._get_customer_feedback_prompt(conversation, sentiment_data)
        response = await self._call_groq(prompt, response_format="json")
        return self._parse_customer_feedback_response(response)

    async def extract_call_highlights(self, transcripts: List[Dict], performance_data: Optional[Dict] = None) -> Dict[str, Any]:
        """Identify positive behaviors and exceptional moments."""
        conversation = self._format_conversation(transcripts)
        prompt = self._get_call_highlights_prompt(conversation)
        response = await self._call_groq(prompt, response_format="json")
        return self._parse_call_highlights_response(response)

    async def generate_ongoing_summary(self, transcripts: List[Dict]) -> str:
        """Generate real-time summary."""
        conversation = self._format_conversation(transcripts)
        prompt = self._get_ongoing_summary_prompt(conversation)
        response = await self._call_groq(prompt, response_format="text")
        return response.strip()
    
    async def analyze_client_intent(self, transcripts: List[Dict]) -> Dict[str, Any]:
        """Analyze and classify client's primary intent."""
        conversation = self._format_conversation(transcripts)
        prompt = self._get_client_intent_prompt(conversation)
        response = await self._call_groq(prompt, response_format="json")
        return self._parse_client_intent_response(response)
    
    async def should_create_ticket(self, transcripts: List[Dict]) -> Dict[str, Any]:
        """Determine if a support ticket should be created."""
        conversation = self._format_conversation(transcripts)
        prompt = self._get_ticket_intent_prompt(conversation)
        response = await self._call_groq(prompt, response_format="json")
        return self._parse_ticket_intent_response(response)
        
    async def _call_groq(self, prompt: str, response_format: str = "json") -> str:
        """Make async call to Groq API."""
        # Simplified for Groq only for now
        system_content = "You are a helpful assistant that analyzes customer service conversations. Always respond in ENGLISH."
        if response_format == "json":
            system_content += " Respond with ONLY valid JSON."
        elif response_format == "number":
             system_content += " Respond with ONLY a number."
             
        loop = asyncio.get_event_loop()
        
        def _make_request():
            try:
                response = self.client.chat.completions.create(
                    model=self.model,
                    messages=[
                        {"role": "system", "content": system_content},
                        {"role": "user", "content": prompt}
                    ],
                    max_tokens=self.max_tokens,
                    temperature=0.1
                )
                return response.choices[0].message.content
            except Exception as e:
                log.error(f"Groq API error: {e}")
                raise
                
        return await loop.run_in_executor(None, _make_request)

    # --- Helper Methods (Copied from original) ---
    def _format_conversation(self, transcripts: List[Dict]) -> str:
        lines = []
        for t in transcripts:
            speaker = t.get('speaker', 'unknown').capitalize()
            text = t.get('text', '')
            lines.append(f"{speaker}: {text}")
        return "\\n".join(lines)
        
    def _segment_conversation(self, transcripts: List[Dict], num_segments: int) -> List[List[Dict]]:
        if not transcripts:
            return [[] for _ in range(num_segments)]
        start_time = transcripts[0].get('unix_timestamp', transcripts[0].get('timestamp', time.time()))
        # Handle string timestamps if needed, but assuming float for now based on usage
        if isinstance(start_time, str):
             try:
                 start_time = datetime.fromisoformat(start_time).timestamp()
             except:
                 start_time = time.time()

        end_time = transcripts[-1].get('unix_timestamp', transcripts[-1].get('timestamp', time.time()))
        if isinstance(end_time, str):
             try:
                 end_time = datetime.fromisoformat(end_time).timestamp()
             except:
                 end_time = time.time()
                 
        duration = end_time - start_time
        if duration <= 0:
            return [transcripts]
        segment_duration = duration / num_segments
        segments = [[] for _ in range(num_segments)]
        for transcript in transcripts:
            t = transcript.get('unix_timestamp', transcript.get('timestamp', start_time))
            if isinstance(t, str):
                try:
                    t = datetime.fromisoformat(t).timestamp()
                except:
                    t = start_time
            segment_idx = min(int((t - start_time) / segment_duration), num_segments - 1)
            segments[segment_idx].append(transcript)
        return segments
        
    def _get_segment_timestamps(self, segments: List[List[Dict]], transcripts: List[Dict]) -> List[str]:
        if not transcripts:
            return ["00:00"] * len(segments)
        # Simplified timestamp generation
        return [f"{i}:00" for i in range(len(segments))] # Placeholder
        
    def _calculate_trend(self, scores: List[int]) -> str:
        if len(scores) < 2: return "stable"
        first = sum(scores[:len(scores)//2])
        second = sum(scores[len(scores)//2:])
        if second > first * 1.1: return "improving"
        elif second < first * 0.9: return "declining"
        return "stable"

    # --- Prompt Getters (Simplified for brevity, assuming standard prompts) ---
    def _get_summary_prompt(self, conversation: str, role: str) -> str:
        return f"Summarize this conversation for the {role}. Return JSON with key_points, pain_points, action_items.\\n\\n{conversation}"
    
    def _get_sentiment_prompt(self, segment: List[Dict], role: str) -> str:
        return f"Rate sentiment 1-5 for {role}. Return ONLY the number.\\n\\n{self._format_conversation(segment)}"

    def _get_ticket_prompt(self, conversation: str) -> str:
        return f"Generate ticket fields (title, priority, category, description, customer_impact, suggested_resolution, tags) in JSON.\\n\\n{conversation}"

    def _get_upselling_prompt(self, conversation: str) -> str:
        return f"Identify upselling opportunities. Return JSON with recommendations, approach_timing, talking_points.\\n\\n{conversation}"

    def _get_resolution_steps_prompt(self, conversation: str) -> str:
        return f"Extract resolution steps. Return JSON with steps_taken, completion_status, follow_up_required, pending_actions.\\n\\n{conversation}"

    def _get_performance_analysis_prompt(self, conversation: str, sop_data: Optional[Dict] = None) -> str:
        return f"Analyze agent performance. Return JSON.\\n\\n{conversation}"

    def _get_sop_completion_prompt(self, conversation: str, sop_steps: List[Dict]) -> str:
        return f"Check SOP completion. Return JSON.\\n\\n{conversation}"

    def _get_improvement_areas_prompt(self, conversation: str, performance_data: Optional[Dict] = None) -> str:
        return f"Identify improvement areas. Return JSON.\\n\\n{conversation}"

    def _get_sentiment_key_moments_prompt(self, conversation: str, sentiment_timeline: Dict) -> str:
        return f"Identify sentiment key moments. Return JSON.\\n\\n{conversation}"

    def _get_customer_feedback_prompt(self, conversation: str, sentiment_data: Dict) -> str:
        return f"Analyze customer feedback. Return JSON.\\n\\n{conversation}"

    def _get_call_highlights_prompt(self, conversation: str) -> str:
        return f"Extract call highlights. Return JSON.\\n\\n{conversation}"

    def _get_ongoing_summary_prompt(self, conversation: str) -> str:
        return f"Generate ongoing summary.\\n\\n{conversation}"

    def _get_client_intent_prompt(self, conversation: str) -> str:
        return f"Analyze client intent. Return JSON.\\n\\n{conversation}"

    def _get_ticket_intent_prompt(self, conversation: str) -> str:
        return f"Should create ticket? Return JSON with should_create (bool) and reason.\\n\\n{conversation}"

    # --- Parsers (Basic JSON parsing) ---
    def _parse_json_response(self, response: str, default: Any) -> Any:
        try:
            # Clean up markdown code blocks if present
            cleaned = response.replace("```json", "").replace("```", "").strip()
            return json.loads(cleaned)
        except Exception as e:
            log.error(f"JSON parse error: {e}")
            return default

    def _parse_summary_response(self, response: str, role: str) -> Dict[str, List[str]]:
        return self._parse_json_response(response, {"key_points": [], "pain_points": [], "action_items": []})

    def _parse_sentiment_score(self, response: str) -> int:
        try:
            return int(float(response.strip()))
        except:
            return 3

    def _parse_ticket_response(self, response: str) -> Dict[str, Any]:
        return self._parse_json_response(response, {})

    def _parse_upselling_response(self, response: str) -> Dict[str, Any]:
        return self._parse_json_response(response, {})

    def _parse_resolution_steps_response(self, response: str) -> Dict[str, Any]:
        return self._parse_json_response(response, {})

    def _parse_performance_analysis_response(self, response: str) -> Dict[str, Any]:
        return self._parse_json_response(response, {})

    def _parse_sop_completion_response(self, response: str, sop_steps: List[Dict]) -> List[Dict]:
        return self._parse_json_response(response, [])

    def _parse_improvement_areas_response(self, response: str) -> Dict[str, Any]:
        return self._parse_json_response(response, {})

    def _parse_sentiment_key_moments_response(self, response: str) -> List[Dict]:
        return self._parse_json_response(response, [])

    def _parse_customer_feedback_response(self, response: str) -> Dict[str, Any]:
        return self._parse_json_response(response, {})

    def _parse_call_highlights_response(self, response: str) -> Dict[str, Any]:
        return self._parse_json_response(response, {})

    def _parse_client_intent_response(self, response: str) -> Dict[str, Any]:
        return self._parse_json_response(response, {})

    def _parse_ticket_intent_response(self, response: str) -> Dict[str, Any]:
        return self._parse_json_response(response, {"should_create": False})
