"""
Ambiguity detection and handling.
"""
from langchain_google_genai import ChatGoogleGenerativeAI
from config.settings import GEMINI_API_KEY
import json


class AmbiguityDetector:
    """Detects and handles ambiguous questions."""

    def __init__(self):
        """Initialize the detector."""
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash",
            google_api_key=GEMINI_API_KEY,
            temperature=0.0
        )

    def detect_ambiguity(self, question: str) -> dict:
        """
        Detect if a question is ambiguous.
        
        Args:
            question: The user's question
            
        Returns:
            Dictionary with ambiguity detection results
        """
        detection_prompt = f"""Analyze this question for ambiguity. Is it unclear or does it need clarification?

Question: {question}

Examples of ambiguous questions:
- "Show me connections between people" (which people? what kind of connections?)
- "Find me something good" (good in what sense?)
- "Who was involved" (involved in what?)

Examples of clear questions:
- "Who acted in The Matrix?" (clear - specific movie)
- "Find movies like Inception" (clear - specific reference)

Respond with ONLY a JSON object:
{{
    "is_ambiguous": true/false,
    "reason": "Why it's ambiguous or empty if not",
    "clarification_question": "Question to ask user if ambiguous, or empty if not"
}}"""

        response = self.llm.invoke(detection_prompt)
        
        try:
            response_text = response.content.strip()
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            json_str = response_text[start_idx:end_idx]
            
            result = json.loads(json_str)
            return result
        except:
            # If parsing fails, assume not ambiguous
            return {
                "is_ambiguous": False,
                "reason": "",
                "clarification_question": ""
            }
