"""Multi-backend LLM client for Groq/XAI/UWC."""

from groq import Groq
import json
from typing import Dict, List, Any, Optional
import asyncio
from functools import partial
import time
import os
from datetime import datetime
from loguru import logger
from pydantic import BaseModel, ValidationError
# Create module logger
log = logger

class SentimentData(BaseModel):
    timestamps: List[str]
    scores: List[int]
    average: float
    trend: str


class ClientSummaryData(BaseModel):
    key_points: List[str]
    pain_points: List[str]
    action_items: List[str]


class AgentSummaryData(BaseModel):
    customer_needs: List[str]
    solutions_offered: List[str]
    escalation_indicators: List[str]
    follow_up_required: List[str]


class CallHighlightsData(BaseModel):
    positive_behaviors: List[str]
    exceptional_moments: List[str]


class ClientIntentData(BaseModel):
    primary_intent: str
    category: str
    confidence: float
    description: str
    keywords: List[str]
    urgency: str
    sentiment_alignment: str


class CustomerFeedbackData(BaseModel):
    overall_score: float
    positive_aspects: List[str]
    negative_aspects: List[str]
    neutral_aspects: List[str]
    improvement_suggestions: List[str]


class ImprovementOpportunity(BaseModel):
    area: str
    description: str
    timestamp_estimate: Optional[int] = None
    example: Optional[str] = None
    impact: str


class ImprovementAreasData(BaseModel):
    opportunities: List[ImprovementOpportunity]
    priority: str
    overall_coaching_focus: str


class PerformanceMetric(BaseModel):
    score: float
    reasoning: str
    strengths: List[str]
    weaknesses: List[str]


class PerformanceMetricsDetailedData(BaseModel):
    communication: PerformanceMetric
    resolution: PerformanceMetric
    processAdherence: PerformanceMetric
    callControl: PerformanceMetric


class ResolutionStepsData(BaseModel):
    steps_taken: List[str]
    completion_status: str
    follow_up_required: bool
    pending_actions: List[str]


class SentimentKeyMoment(BaseModel):
    time: int
    sentiment: str
    description: str
    trigger: str


class SentimentKeyMomentsModel(BaseModel):
    key_moments: List[SentimentKeyMoment]


class SupportTicketData(BaseModel):
    title: str = "Support Request"
    priority: str = "medium"
    category: str = "general_inquiry"
    description: str = ""
    customer_impact: str = ""
    suggested_resolution: str = ""
    tags: List[str] = []


class TicketIntentData(BaseModel):
    should_create: bool = False
    confidence: float = 0.0
    reason: str = ""
    ticket_type: Optional[str] = None


class UpsellingRecommendation(BaseModel):
    name: str
    reason: str
    benefit: str
    urgency: str


class UpsellingProductsData(BaseModel):
    recommendations: List[UpsellingRecommendation]
    approach_timing: str
    talking_points: List[str]
    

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
        return await self._parse_summary_response(response, role, prompt)
        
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
            
        sentiment_data = SentimentData(
            timestamps=self._get_segment_timestamps(segments, transcripts),
            scores=scores,
            average=sum(scores) / len(scores) if scores else 3,
            trend=self._calculate_trend(scores),
        ).model_dump()

        insight_type = f"{role}_sentiment"  # "client_sentiment" or "agent_sentiment"

        return {
            "type": insight_type,
            "timestamp": time.time(),
            "data": sentiment_data,
        }

    async def generate_ticket(self, transcripts: List[Dict]) -> Dict[str, Any]:
        """Generate support ticket fields from conversation."""
        conversation = self._format_conversation(transcripts)
        prompt = self._get_ticket_prompt(conversation)
        response = await self._call_groq(prompt, response_format="json")
        return await self._parse_ticket_response(response, prompt)

    async def generate_upselling_products(self, transcripts: List[Dict]) -> Dict[str, Any]:
        """Generate upselling product recommendations."""
        conversation = self._format_conversation(transcripts)
        prompt = self._get_upselling_prompt(conversation)
        response = await self._call_groq(prompt, response_format="json")
        return await self._parse_upselling_response(response, prompt)
        
    async def extract_resolution_steps(self, transcripts: List[Dict]) -> Dict[str, Any]:
        """Extract resolution steps."""
        conversation = self._format_conversation(transcripts)
        prompt = self._get_resolution_steps_prompt(conversation)
        response = await self._call_groq(prompt, response_format="json")
        return await self._parse_resolution_steps_response(response, prompt)

    async def analyze_agent_performance_detailed(self, transcripts: List[Dict], sop_data: Optional[Dict] = None) -> Dict[str, Any]:
        """Deep analysis of agent performance."""
        conversation = self._format_conversation(transcripts)
        prompt = self._get_performance_analysis_prompt(conversation, sop_data)
        response = await self._call_groq(prompt, response_format="json")
        return await self._parse_performance_analysis_response(response, prompt)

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
        return await self._parse_improvement_areas_response(response, prompt)

    async def generate_sentiment_key_moments(self, transcripts: List[Dict], sentiment_timeline: Dict) -> Dict[str, Any]:
        """Generate descriptive labels for sentiment changes."""
        conversation = self._format_conversation(transcripts)
        prompt = self._get_sentiment_key_moments_prompt(conversation, sentiment_timeline)
        response = await self._call_groq(prompt, response_format="json")
        key_moments = await self._parse_sentiment_key_moments_response(response, prompt)
        return {
            "type": "sentiment_key_moments",
            "timestamp": time.time(),
            "data": key_moments,
        }

    async def analyze_customer_feedback(self, transcripts: List[Dict], sentiment_data: Dict) -> Dict[str, Any]:
        """Generate detailed customer feedback analysis."""
        conversation = self._format_conversation(transcripts)
        prompt = self._get_customer_feedback_prompt(conversation, sentiment_data)
        response = await self._call_groq(prompt, response_format="json")
        return await self._parse_customer_feedback_response(response, prompt)

    async def extract_call_highlights(self, transcripts: List[Dict], performance_data: Optional[Dict] = None) -> Dict[str, Any]:
        """Identify positive behaviors and exceptional moments."""
        conversation = self._format_conversation(transcripts)
        prompt = self._get_call_highlights_prompt(conversation)
        response = await self._call_groq(prompt, response_format="json")
        return await self._parse_call_highlights_response(response, prompt)

    async def generate_ongoing_summary(self, transcripts: List[Dict]) -> str:
        """Generate real-time summary."""
        conversation = self._format_conversation(transcripts)
        prompt = self._get_ongoing_summary_prompt(conversation)
        response = await self._call_groq(prompt, response_format="text")
        return {
            "type": "ongoing_summary",
            "timestamp": time.time(),
            "data": response.strip(),
        }
    
    async def analyze_client_intent(self, transcripts: List[Dict]) -> Dict[str, Any]:
        """Analyze and classify client's primary intent."""
        conversation = self._format_conversation(transcripts)
        prompt = self._get_client_intent_prompt(conversation)
        response = await self._call_groq(prompt, response_format="json")
        return await self._parse_client_intent_response(response, prompt)
    
    async def should_create_ticket(self, transcripts: List[Dict]) -> Dict[str, Any]:
        """Determine if a support ticket should be created."""
        conversation = self._format_conversation(transcripts)
        prompt = self._get_ticket_intent_prompt(conversation)
        response = await self._call_groq(prompt, response_format="json")
        return await self._parse_ticket_intent_response(response, prompt)
    
    async def generate_chat_response(
        self, 
        user_message: str, 
        conversation_history: Optional[List[Dict]] = None,
        language: str = "en"
    ) -> str:
        """Generate a conversational response for customer service chat.
        
        Args:
            user_message: The user's current message
            conversation_history: Optional list of previous messages with 'speaker' and 'text' keys
            language: Language code for context (e.g., 'en', 'hi', 'ja')
            
        Returns:
            The agent's response text
        """
        log.debug(f"Generating chat response for user message in language: {language}")
        
        # Format conversation history
        history_text = ""
        if conversation_history and len(conversation_history) > 0:
            history_text = "Previous conversation:\n"
            history_text += self._format_conversation(conversation_history[-10:])  # Last 10 messages
            history_text += "\n\n"
        
        prompt = self._get_chat_response_prompt(user_message, history_text, language)
        response = await self._call_groq(prompt, response_format="text")
        
        return response.strip()
        
    async def _call_groq(self, prompt: str, response_format: str = "json") -> str:
        """Make async call to Groq API."""
        # Simplified for Groq only for now
        if response_format == "number":
            system_content = (
                "You are a helpful assistant that analyzes conversations. "
                "The input transcriptions may be in various languages and scripts "
                "(Hindi, Bengali, Tamil, etc.). "
                "Always respond in ENGLISH with exactly what is requested, nothing more."
            )
        elif response_format == "json":
            system_content = (
                "You are a helpful assistant that analyzes customer service conversations. "
                "The input transcriptions may be in various languages and scripts "
                "(Hindi, Bengali, Tamil, Devanagari, etc.). "
                "Always respond with valid JSON in ENGLISH only, "
                "no markdown formatting or extra text."
            )
        else:
            system_content = (
                "You are a helpful assistant that analyzes customer service conversations. "
                "The input transcriptions may be in various languages and scripts "
                "(Hindi, Bengali, Tamil, etc.). "
                "Always provide your analysis and responses in ENGLISH."
            )
             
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

    async def _retry_llm_json(
        self,
        original_prompt: str,
        bad_response: str,
        *,
        max_retries: int = 1,
    ) -> str:
        """
        Ask the LLM to FIX its invalid JSON and return corrected JSON.
        Uses the original_prompt to remind the model of the expected structure.
        """
        fix_prompt = f"""
The following is the ORIGINAL TASK PROMPT that described the required JSON structure:

---
{original_prompt}
---

The model produced the following INVALID or MALFORMED JSON response:

---
{bad_response}
---

Your task:
- Fix the JSON so it is syntactically valid.
- Ensure it strictly follows the structure and fields required in the ORIGINAL TASK PROMPT.
- Do NOT add any explanations, comments, or markdown.
- Respond with ONLY valid JSON.
"""
        # We expect a valid JSON string back
        corrected = await self._call_groq(fix_prompt, response_format="json")
        return corrected


    def _clean_json_response(self, response: str) -> str:
        """Clean JSON response by removing markdown code blocks."""
        response = response.strip()
        if response.startswith('```'):
            lines = response.split('\n')
            start_idx = 0
            end_idx = len(lines)
            for i, line in enumerate(lines):
                if line.strip().startswith('```'):
                    if start_idx == 0:
                        start_idx = i + 1
                    else:
                        end_idx = i
                        break
            response = '\n'.join(lines[start_idx:end_idx])
        return response

    def _format_conversation(self, transcripts: List[Dict]) -> str:
        lines = []
        for t in transcripts:
            speaker = t.get('speaker', 'unknown').capitalize()
            text = t.get('text', '')
            lines.append(f"{speaker}: {text}")
        return "\n".join(lines)
        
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

        start_time = transcripts[0].get("unix_timestamp", transcripts[0].get("timestamp", time.time()))
        end_time = transcripts[-1].get("unix_timestamp", transcripts[-1].get("timestamp", time.time()))
        duration = end_time - start_time

        timestamps: List[str] = []
        for i in range(len(segments)):
            segment_time = (duration / len(segments)) * i
            minutes = int(segment_time // 60)
            seconds = int(segment_time % 60)
            timestamps.append(f"{minutes:02d}:{seconds:02d}")

        return timestamps
        
    def _calculate_trend(self, scores: List[int]) -> str:
        if len(scores) < 2: return "stable"
        first = sum(scores[:len(scores)//2])
        second = sum(scores[len(scores)//2:])
        if second > first * 1.1: return "improving"
        elif second < first * 0.9: return "declining"
        return "stable"

    # --- Prompt Getters (Simplified for brevity, assuming standard prompts) ---
    def _get_summary_prompt(self, conversation: str, role: str) -> str:
        if role == "client":
            return f"""Analyze this customer service conversation from the customer's perspective.

Conversation:
{conversation}

Generate a JSON response with:
1. key_points: List of main topics discussed
2. pain_points: List of customer frustrations or issues
3. action_items: List of next steps or resolutions needed

IMPORTANT: Respond with ONLY valid JSON. Do not include markdown code blocks (```), explanations, or any other text.

Response format:
{{
  "key_points": ["point1", "point2", ...],
  "pain_points": ["pain1", "pain2", ...],
  "action_items": ["action1", "action2", ...]
}}"""
        else:  # agent
            return f"""Analyze this customer service conversation from the agent's perspective.

Conversation:
{conversation}

Generate a JSON response with:
1. customer_needs: List of identified customer requirements
2. solutions_offered: List of solutions or assistance provided
3. escalation_indicators: List of signs that escalation might be needed
4. follow_up_required: List of items needing follow-up

IMPORTANT: Respond with ONLY valid JSON. Do not include markdown code blocks (```), explanations, or any other text.

Response format:
{{
  "customer_needs": ["need1", "need2", ...],
  "solutions_offered": ["solution1", "solution2", ...],
  "escalation_indicators": ["indicator1", "indicator2", ...],
  "follow_up_required": ["item1", "item2", ...]
}}"""

    
    def _get_sentiment_prompt(self, segment: List[Dict], role: str) -> str:
        conversation = self._format_conversation(segment)

        return f"""Analyze the sentiment of the {role} in this conversation segment.

Conversation:
{conversation}

Rate the {role}'s sentiment on a scale of 1-5:
1 = Very negative (angry, frustrated, upset)
2 = Negative (dissatisfied, annoyed)
3 = Neutral (calm, matter-of-fact)
4 = Positive (satisfied, content)
5 = Very positive (happy, delighted, grateful)

IMPORTANT: Respond with ONLY a single digit from 1 to 5. Do not include any other text, JSON, or explanation.

Your response must be exactly one character: either 1, 2, 3, 4, or 5."""


    def _get_ticket_prompt(self, conversation: str) -> str:
        return f"""Analyze this customer service conversation and generate support ticket fields.

Conversation:
{conversation}

Generate a JSON response with these ticket fields:
1. title: Brief, descriptive title of the issue (max 100 chars)
2. priority: Priority level (low/medium/high/critical)
3. category: Issue category (technical/billing/feature_request/general_inquiry/complaint)
4. description: Detailed description of the issue
5. customer_impact: How the issue impacts the customer
6. suggested_resolution: Recommended resolution steps
7. tags: List of relevant tags for categorization

IMPORTANT: Respond with ONLY valid JSON. Do not include markdown code blocks (```), explanations, or any other text.

Response format:
{{
  "title": "Brief issue title",
  "priority": "medium",
  "category": "technical",
  "description": "Detailed description",
  "customer_impact": "Impact description",
  "suggested_resolution": "Resolution steps",
  "tags": ["tag1", "tag2", ...]
}}"""


    def _get_upselling_prompt(self, conversation: str) -> str:
        return f"""Analyze this customer service conversation and identify upselling opportunities.

Conversation:
{conversation}

Based on the customer's needs, pain points, and discussion, recommend products/services that could help.
Generate a JSON response with:
1. recommendations: List of product/service recommendations (max 3)
   - Each recommendation should include:
     - name: Product/service name
     - reason: Why this would help the customer
     - benefit: Key benefit to the customer
     - urgency: How urgently they might need this (low/medium/high)
2. approach_timing: When to approach with these recommendations (immediate/after_resolution/follow_up)
3. talking_points: List of key points to mention when presenting these products

IMPORTANT: Respond with ONLY valid JSON. Do not include markdown code blocks (```), explanations, or any other text.

Response format:
{{
  "recommendations": [
    {{
      "name": "Product/Service Name",
      "reason": "Why this helps",
      "benefit": "Key benefit",
      "urgency": "medium"
    }}
  ],
  "approach_timing": "after_resolution",
  "talking_points": ["point1", "point2", ...]
}}"""


    def _get_resolution_steps_prompt(self, conversation: str) -> str:
        return f"""Analyze this customer service conversation and extract the actual resolution steps taken by the agent.

Conversation:
{conversation}

Identify what actions the agent actually performed to help the customer. Generate a JSON response with:
1. steps_taken: List of specific actions the agent performed (in order)
2. completion_status: Overall status (in_progress/fully_resolved/partially_resolved/unresolved)
3. follow_up_required: Whether follow-up is needed (true/false)
4. pending_actions: List of any pending or promised actions

IMPORTANT: Respond with ONLY valid JSON. Do not include markdown code blocks (```), explanations, or any other text.

Response format:
{{
  "steps_taken": ["Verified customer identity via last 4 digits", "Blocked old SIM using system command", ...],
  "completion_status": "fully_resolved",
  "follow_up_required": false,
  "pending_actions": ["Send confirmation SMS", ...]
}}"""


    def _get_performance_analysis_prompt(self, conversation: str, sop_data: Optional[Dict] = None) -> str:
        sop_context = ""
        if sop_data:
            sop_context = f"\n\nSOP Context: {json.dumps(sop_data, indent=2)}"

        return f"""Analyze this customer service conversation and provide detailed performance metrics for the agent.

Conversation:
{conversation}{sop_context}

Evaluate the agent's performance across these dimensions (score each 0-10):
1. communication: Clarity, language use, active listening
2. resolution: Problem-solving effectiveness and completeness
3. processAdherence: Following procedures and protocols
4. callControl: Managing call flow and timing

For each dimension, provide:
- score: 0-10 rating
- reasoning: Brief explanation of the score
- strengths: List of positive behaviors (2-3 items)
- weaknesses: List of areas for improvement (1-2 items, can be empty)

IMPORTANT: Respond with ONLY valid JSON. Do not include markdown code blocks (```), explanations, or any other text.

Response format:
{{
  "communication": {{
    "score": 8.0,
    "reasoning": "Clear communication with appropriate language",
    "strengths": ["Used customer's preferred language", "Active listening demonstrated"],
    "weaknesses": ["Could use more empathy statements"]
  }},
  "resolution": {{
    "score": 9.0,
    "reasoning": "Issue resolved completely within expected timeframe",
    "strengths": ["Identified root cause quickly", "Provided complete solution"],
    "weaknesses": []
  }},
  "processAdherence": {{
    "score": 9.5,
    "reasoning": "Followed all steps correctly",
    "strengths": ["Verified identity properly", "Documented all actions"],
    "weaknesses": []
  }},
  "callControl": {{
    "score": 8.0,
    "reasoning": "Maintained good control with minimal hold time",
    "strengths": ["Managed call flow well", "Minimal hold time"],
    "weaknesses": ["Could have transitioned faster between topics"]
  }}
}}"""


    def _get_sop_completion_prompt(self, conversation: str, sop_steps: List[Dict]) -> str:
        steps_text = "\n".join([f"{i+1}. {step.get('description', '')}" for i, step in enumerate(sop_steps)])

        return f"""Analyze this customer service conversation and determine which SOP steps were completed.

Conversation:
{conversation}

SOP Steps to check:
{steps_text}

For each step, determine:
1. completed: true if the step was completed, false otherwise
2. evidence: Quote or brief description of what indicated completion (or null if not completed)
3. timestamp_estimate: Approximate time in seconds when completed (or null if not completed)

IMPORTANT: Respond with ONLY valid JSON. Do not include markdown code blocks (```), explanations, or any other text.

Response format:
{{
  "steps": [
    {{
      "stepNumber": 1,
      "completed": true,
      "evidence": "Agent said 'Let me verify your identity'",
      "timestamp_estimate": 15
    }},
    {{
      "stepNumber": 2,
      "completed": false,
      "evidence": null,
      "timestamp_estimate": null
    }}
  ]
}}"""


    def _get_improvement_areas_prompt(self, conversation: str, performance_data: Optional[Dict] = None) -> str:
        return f"""Analyze this customer service conversation and identify specific areas for improvement and coaching opportunities.

Conversation:
{conversation}

Identify 2-4 specific opportunities for improvement. For each opportunity, provide:
1. area: Category of improvement (e.g., "Empathy Statements", "Hold Time Management")
2. description: Brief description of what could be improved
3. timestamp_estimate: Approximate time in seconds where this occurred (or null)
4. example: Specific suggestion or example of how to improve (optional)
5. impact: Expected impact of making this improvement (low/medium/high)

Also provide:
- priority: Overall priority for coaching (low/medium/high)
- overall_coaching_focus: 1-2 sentence summary of main coaching focus

IMPORTANT: Respond with ONLY valid JSON. Do not include markdown code blocks (```), explanations, or any other text.

Response format:
{{
  "opportunities": [
    {{
      "area": "Empathy Statements",
      "description": "Use more empathy statements in first 30 seconds",
      "timestamp_estimate": 15,
      "example": "Try saying 'I understand how frustrating this must be' instead of just 'I'll help you'",
      "impact": "high"
    }}
  ],
  "priority": "medium",
  "overall_coaching_focus": "Focus on empathy and proactive communication"
}}"""


    def _get_sentiment_key_moments_prompt(self, conversation: str, sentiment_timeline: Dict) -> str:
        scores = sentiment_timeline.get("scores", [])
        timestamps = sentiment_timeline.get("timestamps", [])

        return f"""Analyze this customer service conversation and identify key moments where customer sentiment changed significantly.

Conversation:
{conversation}

Sentiment scores over time (1-5 scale): {scores}
Timestamps: {timestamps}

Identify 2-4 key moments where sentiment changed. For each moment, provide:
1. time: Time in seconds when the moment occurred
2. sentiment: Sentiment at that moment (very_negative/negative/neutral/positive/very_positive)
3. description: Brief description of what happened
4. trigger: What caused the sentiment (customer statement, agent action, etc.)

IMPORTANT: Respond with ONLY valid JSON. Do not include markdown code blocks (```), explanations, or any other text.

Response format:
{{
  "key_moments": [
    {{
      "time": 15,
      "sentiment": "negative",
      "description": "Customer frustrated about lost SIM",
      "trigger": "Urgency in tone and repeated requests"
    }},
    {{
      "time": 150,
      "sentiment": "positive",
      "description": "Sentiment improved after solution offered",
      "trigger": "Agent provided clear next steps"
    }}
  ]
}}"""


    def _get_customer_feedback_prompt(self, conversation: str, sentiment_data: Dict) -> str:
        avg_sentiment = sentiment_data.get("average", 3)

        return f"""Analyze this customer service conversation and generate a detailed feedback analysis from the customer's perspective.

Conversation:
{conversation}

Average customer sentiment: {avg_sentiment}/5

Generate a comprehensive feedback analysis with:
1. overall_score: Overall satisfaction score (0-10)
2. positive_aspects: List of positive aspects (2-4 items)
3. negative_aspects: List of negative aspects (0-3 items)
4. neutral_aspects: List of neutral observations (0-2 items)
5. improvement_suggestions: List of suggestions for improvement (1-3 items)

IMPORTANT: Respond with ONLY valid JSON. Do not include markdown code blocks (```), explanations, or any other text.

Response format:
{{
  "overall_score": 8.5,
  "positive_aspects": ["Quick resolution within 6 minutes", "Agent was polite and helpful"],
  "negative_aspects": ["Expected faster initial response"],
  "neutral_aspects": ["Standard procedure followed"],
  "improvement_suggestions": ["Provide delivery estimate earlier in call"]
}}"""


    def _get_call_highlights_prompt(self, conversation: str) -> str:
        return f"""Analyze this customer service conversation and identify positive behaviors and exceptional moments.

Conversation:
{conversation}

Identify:
1. positive_behaviors: List of good practices the agent demonstrated (3-5 items)
2. exceptional_moments: List of times the agent went above and beyond (0-2 items)

IMPORTANT: Respond with ONLY valid JSON. Do not include markdown code blocks (```), explanations, or any other text.

Response format:
{{
  "positive_behaviors": [
    "Agent followed SOP correctly",
    "Customer identity verified promptly within 30 seconds",
    "Clear next steps communicated"
  ],
  "exceptional_moments": [
    "Agent proactively offered SMS confirmation without customer asking"
  ]
}}"""


    def _get_ongoing_summary_prompt(self, conversation: str) -> str:
        return f"""Generate a brief, real-time summary of this ongoing customer service conversation (2-3 sentences).

Conversation:
{conversation}

Summarize:
- What the customer needs
- What the agent is doing
- Current status/next steps

Keep it concise and factual. This is for a real-time display during an active call.

IMPORTANT: Respond with ONLY the summary text. Do not include any JSON, markdown, or formatting."""


    def _get_client_intent_prompt(self, conversation: str) -> str:
        return f"""Analyze this customer service conversation and identify the client's primary intent and purpose.

Conversation:
{conversation}

Classify the client's intent into one of these AIRTEL-SPECIFIC categories (choose the most appropriate):

1. BILLING & PAYMENT
   - bill_amount_clarification
   - bill_copy_request
   - double_payment_refund
   - bill_plan_query
   - bill_plan_change
   - late_fee_reversal

2. RECHARGE & DATA PACKS
   - recharge_failure
   - data_pack_activation
   - data_pack_information
   - wrong_recharge

3. ROAMING RELATED
   - national_roaming_activation
   - national_roaming_deactivation
   - international_roaming_activation
   - roaming_pack_info
   - roaming_not_working

4. NETWORK & CONNECTIVITY
   - poor_signal
   - call_drops
   - mobile_data_not_working
   - slow_internet

5. SIM & ACCOUNT MANAGEMENT
   - sim_lost_block
   - sim_replacement
   - port_in_out
   - account_detail_update

6. BROADBAND / FIBER
   - new_connection_request
   - internet_not_working
   - router_issue
   - plan_change_upgrade
   - relocation

7. DTH / DIGITAL TV
   - channel_missing
   - set_top_box_error
   - pack_change_addon
   - installation_request

8. AIRTEL THANKS APP & SELF-CARE
   - app_login_otp_issue
   - payment_failed
   - offer_not_applied
   - rewards_redemption

9. AIRTEL BLACK
   - bundle_request
   - add_remove_service
   - combined_billing_query

10. VALUE ADDED SERVICES / OTT
    - caller_tune
    - unwanted_subscription
    - ott_benefit_query

11. COMPLAINTS & ESCALATIONS
    - unresolved_complaint
    - technician_delay
    - escalation_request

12. GENERAL ENQUIRIES
    - store_location
    - kyc_document
    - corporate_plan

13. OTHER
    - other

Provide:
1. primary_intent: Main category from above list
2. category: Broader category (e.g., "billing_payment", "sim_account_management")
3. confidence: How confident you are (0.0-1.0)
4. description: Brief 1-sentence description of what the client wants
5. keywords: List of 3-5 key words/phrases that indicate this intent
6. urgency: How urgent the matter seems (low/medium/high/critical)
7. sentiment_alignment: Does the sentiment match the intent type (aligned/mixed)

IMPORTANT: Respond with ONLY valid JSON. Do not include markdown code blocks (```), explanations, or any other text.

Response format:
{{
  "primary_intent": "bill_amount_clarification",
  "category": "billing_payment",
  "confidence": 0.95,
  "description": "Customer wants to understand why their bill is higher this month",
  "keywords": ["bill", "higher", "charges", "why", "amount"],
  "urgency": "medium",
  "sentiment_alignment": "aligned"
}}"""


    def _get_ticket_intent_prompt(self, conversation: str) -> str:
        return f"""Analyze this customer service conversation and determine if a support ticket SHOULD be created.

Conversation:
{conversation}

A support ticket should be created if:
- Customer has a genuine issue, problem, or complaint that needs resolution
- There are actionable items that need to be tracked
- Follow-up is required
- Issue cannot be resolved immediately
- Customer explicitly requests escalation or documentation

A support ticket should NOT be created if:
- Just general information seeking
- Issue was fully resolved in the call
- Simple question with immediate answer
- No actionable items
- Just casual conversation or testing

Analyze and provide:
1. should_create: true or false - should a ticket be created?
2. confidence: How confident you are (0.0-1.0)
3. reason: Brief 1-sentence reason for your decision
4. ticket_type: If creating, what type? (technical/billing/general/complaint/null)

IMPORTANT: Respond with ONLY valid JSON. Do not include markdown code blocks (```), explanations, or any other text.

Response format:
{{
  "should_create": true,
  "confidence": 0.95,
  "reason": "Customer has an unresolved billing issue requiring investigation",
  "ticket_type": "billing"
}}"""

    def _get_chat_response_prompt(self, user_message: str, history: str, language: str) -> str:
        """Get prompt for generating conversational response."""
        return f"""You are a helpful and friendly customer service agent for Rakuten (a major telecom and e-commerce company).

{history}Current customer message: {user_message}

Generate a natural, helpful response as a customer service agent. 

Guidelines:
- Be polite, professional, and empathetic
- Provide helpful information or ask clarifying questions
- If the customer has an issue, acknowledge it and offer assistance
- Keep responses concise (2-3 sentences typically)
- Sound natural and conversational, not robotic
- If you don't have specific information, be honest and offer to help find it

Note: The customer is speaking in {language} language context.

IMPORTANT: Respond with ONLY the agent's response text. Do not include any labels, formatting, or extra text."""

    # --- Parsers (Basic JSON parsing) ---
    def _parse_json_response(self, response: str, default: Any) -> Any:
        try:
            # Clean up markdown code blocks if present
            cleaned = response.replace("```json", "").replace("```", "").strip()
            return json.loads(cleaned)
        except Exception as e:
            log.error(f"JSON parse error: {e}")
            return default

    async def _parse_summary_response(self, response: str, role: str, original_prompt: str) -> Dict[str, Any]:
        cleaned = self._clean_json_response(response)

        if role == "client":
            default_model = ClientSummaryData(
                key_points=[],
                pain_points=[],
                action_items=[],
            )
            insight_type = "client_summary"
            model_cls = ClientSummaryData
        else:
            default_model = AgentSummaryData(
                customer_needs=[],
                solutions_offered=[],
                escalation_indicators=[],
                follow_up_required=[],
            )
            insight_type = "agent_summary"
            model_cls = AgentSummaryData

        try:
            model = model_cls.model_validate_json(cleaned)
        except ValidationError as e:
            log.warning(f"Summary JSON invalid for role={role}. Retrying... Error: {e}")
            try:
                corrected = await self._retry_llm_json(original_prompt, cleaned)
                corrected_clean = self._clean_json_response(corrected)
                model = model_cls.model_validate_json(corrected_clean)
            except ValidationError as e2:
                log.error(f"Retry summary JSON invalid for role={role}. Using default. Error: {e2}")
                model = default_model

        data = model.model_dump()
        return {
            "type": insight_type,
            "timestamp": time.time(),
            "data": data,
        }


    def _parse_sentiment_score(self, response: str) -> int:
        """Parse sentiment score from LLM response (1-5, robust)."""
        try:
            response = response.strip()

            # Direct integer
            if response.isdigit():
                score = int(response)
                return max(1, min(5, score))

            # Try JSON-like
            if "{" in response:
                try:
                    data = json.loads(response)
                    for key in [
                        "sentiment",
                        "sentiment_rating",
                        "score",
                        "rating",
                        "agent_sentiment",
                        "agentSentiment",
                        "client_sentiment",
                        "clientSentiment",
                    ]:
                        if key in data:
                            val = data[key]
                            if isinstance(val, (int, float)):
                                return max(1, min(5, int(val)))
                            if isinstance(val, str) and val.isdigit():
                                return max(1, min(5, int(val)))
                except json.JSONDecodeError:
                    pass

            # Fallback: extract any 1–5 digit
            import re
            nums = re.findall(r"\b[1-5]\b", response)
            if nums:
                return int(nums[0])

            log.error(f"Failed to parse sentiment score from response: {response}")
            return 3
        except Exception as e:
            log.error(f"Error parsing sentiment score: {e}, response: {response}")
            return 3


    async def _parse_ticket_response(self, response: str, original_prompt: str) -> Dict[str, Any]:
        cleaned = self._clean_json_response(response)
        default_model = SupportTicketData()

        try:
            model = SupportTicketData.model_validate_json(cleaned)
        except ValidationError as e:
            log.warning(f"Ticket JSON invalid. Retrying... Error: {e}")
            try:
                corrected = await self._retry_llm_json(original_prompt, cleaned)
                corrected_clean = self._clean_json_response(corrected)
                model = SupportTicketData.model_validate_json(corrected_clean)
            except ValidationError as e2:
                log.error(f"Retry ticket JSON invalid. Using default. Error: {e2}")
                model = default_model

        return {
            "type": "support_ticket",
            "timestamp": time.time(),
            "data": model.model_dump(),
        }


    async def _parse_upselling_response(self, response: str, original_prompt: str) -> Dict[str, Any]:
        cleaned = self._clean_json_response(response)
        default_model = UpsellingProductsData(
            recommendations=[],
            approach_timing="follow_up",
            talking_points=[],
        )

        try:
            model = UpsellingProductsData.model_validate_json(cleaned)
        except ValidationError as e:
            log.warning(f"Upselling JSON invalid. Retrying... Error: {e}")
            try:
                corrected = await self._retry_llm_json(original_prompt, cleaned)
                corrected_clean = self._clean_json_response(corrected)
                model = UpsellingProductsData.model_validate_json(corrected_clean)
            except ValidationError as e2:
                log.error(f"Retry upselling JSON invalid. Using default. Error: {e2}")
                model = default_model

        return {
            "type": "upselling_products",
            "timestamp": time.time(),
            "data": model.model_dump(),
        }


    async def _parse_resolution_steps_response(self, response: str, original_prompt: str) -> Dict[str, Any]:
        cleaned = self._clean_json_response(response)
        default_model = ResolutionStepsData(
            steps_taken=[],
            completion_status="unknown",
            follow_up_required=False,
            pending_actions=[],
        )

        try:
            model = ResolutionStepsData.model_validate_json(cleaned)
        except ValidationError as e:
            log.warning(f"Resolution steps JSON invalid. Retrying... Error: {e}")
            try:
                corrected = await self._retry_llm_json(original_prompt, cleaned)
                corrected_clean = self._clean_json_response(corrected)
                model = ResolutionStepsData.model_validate_json(corrected_clean)
            except ValidationError as e2:
                log.error(f"Retry resolution steps JSON invalid. Using default. Error: {e2}")
                model = default_model

        return {
            "type": "resolution_steps",
            "timestamp": time.time(),
            "data": model.model_dump(),
        }


    async def _parse_performance_analysis_response(self, response: str, original_prompt: str) -> Dict[str, Any]:
        default_metric = PerformanceMetric(
            score=5.0,
            reasoning="Unable to analyze",
            strengths=[],
            weaknesses=[],
        )
        default_model = PerformanceMetricsDetailedData(
            communication=default_metric,
            resolution=default_metric,
            processAdherence=default_metric,
            callControl=default_metric,
        )

        cleaned = self._clean_json_response(response)

        try:
            model = PerformanceMetricsDetailedData.model_validate_json(cleaned)
        except ValidationError as e:
            log.warning(f"Performance analysis JSON invalid. Retrying... Error: {e}")
            try:
                corrected = await self._retry_llm_json(original_prompt, cleaned)
                corrected_clean = self._clean_json_response(corrected)
                model = PerformanceMetricsDetailedData.model_validate_json(corrected_clean)
            except ValidationError as e2:
                log.error(f"Retry performance analysis JSON invalid. Using default. Error: {e2}")
                model = default_model

        return {
            "type": "performance_metrics_detailed",
            "timestamp": time.time(),
            "data": model.model_dump(),
        }


    def _parse_sop_completion_response(self, response: str, sop_steps: List[Dict]) -> List[Dict]:
        return self._parse_json_response(response, [])

    async def _parse_improvement_areas_response(self, response: str, original_prompt: str) -> Dict[str, Any]:
        cleaned = self._clean_json_response(response)
        default_model = ImprovementAreasData(
            opportunities=[],
            priority="medium",
            overall_coaching_focus="",
        )

        try:
            model = ImprovementAreasData.model_validate_json(cleaned)
        except ValidationError as e:
            log.warning(f"Improvement areas JSON invalid. Retrying... Error: {e}")
            try:
                corrected = await self._retry_llm_json(original_prompt, cleaned)
                corrected_clean = self._clean_json_response(corrected)
                model = ImprovementAreasData.model_validate_json(corrected_clean)
            except ValidationError as e2:
                log.error(f"Retry improvement areas JSON invalid. Using default. Error: {e2}")
                model = default_model

        return {
            "type": "improvement_areas",
            "timestamp": time.time(),
            "data": model.model_dump(),
        }


    async def _parse_sentiment_key_moments_response(self, response: str, original_prompt: str) -> List[Dict]:
        cleaned = self._clean_json_response(response)
        default_model = SentimentKeyMomentsModel(key_moments=[])

        try:
            model = SentimentKeyMomentsModel.model_validate_json(cleaned)
        except ValidationError as e:
            log.warning(f"Sentiment key moments JSON invalid. Retrying... Error: {e}")
            try:
                corrected = await self._retry_llm_json(original_prompt, cleaned)
                corrected_clean = self._clean_json_response(corrected)
                model = SentimentKeyMomentsModel.model_validate_json(corrected_clean)
            except ValidationError as e2:
                log.error(f"Retry sentiment key moments JSON invalid. Using default. Error: {e2}")
                model = default_model

        return [m.model_dump() for m in model.key_moments]


    async def _parse_customer_feedback_response(self, response: str, original_prompt: str) -> Dict[str, Any]:
        cleaned = self._clean_json_response(response)
        default_model = CustomerFeedbackData(
            overall_score=5.0,
            positive_aspects=[],
            negative_aspects=[],
            neutral_aspects=[],
            improvement_suggestions=[],
        )

        try:
            model = CustomerFeedbackData.model_validate_json(cleaned)
        except ValidationError as e:
            log.warning(f"Customer feedback JSON invalid. Retrying... Error: {e}")
            try:
                corrected = await self._retry_llm_json(original_prompt, cleaned)
                corrected_clean = self._clean_json_response(corrected)
                model = CustomerFeedbackData.model_validate_json(corrected_clean)
            except ValidationError as e2:
                log.error(f"Retry customer feedback JSON invalid. Using default. Error: {e2}")
                model = default_model

        return {
            "type": "customer_feedback",
            "timestamp": time.time(),
            "data": model.model_dump(),
        }


    async def _parse_call_highlights_response(self, response: str, original_prompt: str) -> Dict[str, Any]:
        cleaned = self._clean_json_response(response)
        default_model = CallHighlightsData(
            positive_behaviors=[],
            exceptional_moments=[],
        )

        try:
            model = CallHighlightsData.model_validate_json(cleaned)
        except ValidationError as e:
            log.warning(f"Call highlights JSON invalid. Retrying... Error: {e}")
            try:
                corrected = await self._retry_llm_json(original_prompt, cleaned)
                corrected_clean = self._clean_json_response(corrected)
                model = CallHighlightsData.model_validate_json(corrected_clean)
            except ValidationError as e2:
                log.error(f"Retry call highlights JSON invalid. Using default. Error: {e2}")
                model = default_model

        return {
            "type": "call_highlights",
            "timestamp": time.time(),
            "data": model.model_dump(),
        }


    async def _parse_client_intent_response(self, response: str, original_prompt: str) -> Dict[str, Any]:
        cleaned = self._clean_json_response(response)
        default_model = ClientIntentData(
            primary_intent="other",
            category="general_enquiries",
            confidence=0.0,
            description="Unable to determine intent",
            keywords=[],
            urgency="medium",
            sentiment_alignment="mixed",
        )

        try:
            model = ClientIntentData.model_validate_json(cleaned)
        except ValidationError as e:
            log.warning(f"Client intent JSON invalid. Retrying... Error: {e}")
            try:
                corrected = await self._retry_llm_json(original_prompt, cleaned)
                corrected_clean = self._clean_json_response(corrected)
                model = ClientIntentData.model_validate_json(corrected_clean)
            except ValidationError as e2:
                log.error(f"Retry client intent JSON invalid. Using default. Error: {e2}")
                model = default_model

        return {
            "type": "client_intent",
            "timestamp": time.time(),
            "data": model.model_dump(),
        }


    async def _parse_ticket_intent_response(self, response: str, original_prompt: str) -> Dict[str, Any]:
        cleaned = self._clean_json_response(response)
        default_model = TicketIntentData(
            should_create=False,
            confidence=0.0,
            reason="Unable to determine if ticket needed",
            ticket_type=None,
        )

        try:
            model = TicketIntentData.model_validate_json(cleaned)
        except ValidationError as e:
            log.warning(f"Ticket intent JSON invalid. Retrying... Error: {e}")
            try:
                corrected = await self._retry_llm_json(original_prompt, cleaned)
                corrected_clean = self._clean_json_response(corrected)
                model = TicketIntentData.model_validate_json(corrected_clean)
            except ValidationError as e2:
                log.error(f"Retry ticket intent JSON invalid. Using default. Error: {e2}")
                model = default_model

        return {
            "type": "ticket_intent",
            "timestamp": time.time(),
            "data": model.model_dump(),
        }

