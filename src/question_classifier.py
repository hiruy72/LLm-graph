"""
Question classification to determine which handler to use.
"""
from langchain_google_genai import ChatGoogleGenerativeAI
from config.settings import GEMINI_API_KEY
import json


class QuestionClassifier:
    """Classifies questions into one of four types."""

    def __init__(self):
        """Initialize the classifier."""
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash",
            google_api_key=GEMINI_API_KEY,
            temperature=0.0
        )

    def classify(self, question: str, context: str = "") -> str:
        """
        Classify a question into one of four types.
        
        Args:
            question: The user's question
            context: Conversation context
            
        Returns:
            One of: 'graph_traversal', 'vector_search', 'hybrid_search', 'complex_multi_step'
        """
        classification_prompt = f"""Classify this question into ONE category based on what technique is needed to answer it.

{f"Conversation Context: {context}" if context else ""}

Question: {question}

Categories:
1. graph_traversal - Direct relationship questions like "Who acted in X?" or "What movies did Y direct?"
2. vector_search - Semantic similarity/recommendation like "Movies similar to X" or "Find dark thrillers"
3. hybrid_search - Combines semantic + graph like "Dark movies similar to X starring Y"
4. complex_multi_step - Requires multiple queries where each depends on the previous like "Compare career paths of..." or "Who is most connected..."

Respond with ONLY a JSON object:
{{
    "classification": "graph_traversal|vector_search|hybrid_search|complex_multi_step",
    "reasoning": "Brief explanation of why this classification"
}}"""

        response = self.llm.invoke(classification_prompt)
        
        try:
            response_text = response.content.strip()
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            json_str = response_text[start_idx:end_idx]
            
            classification = json.loads(json_str)
            return classification.get("classification", "graph_traversal")
        except:
            # Default to graph traversal if parsing fails
            return "graph_traversal"
