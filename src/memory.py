"""
Conversation memory management for multi-turn dialogues.
"""
from typing import List, Dict, Tuple
from datetime import datetime


class ConversationMemory:
    """Manages conversation history for follow-up question support."""

    def __init__(self, max_history: int = 10):
        """
        Initialize conversation memory.
        
        Args:
            max_history: Maximum number of exchanges to keep in memory
        """
        self.max_history = max_history
        self.history: List[Dict[str, str]] = []
        self.context: Dict[str, any] = {}

    def add_exchange(self, question: str, answer: str, query_type: str = None, metadata: Dict = None):
        """
        Add a question-answer pair to memory.
        
        Args:
            question: User's question
            answer: System's answer
            query_type: Type of query (graph_traversal, vector_search, agent, etc.)
            metadata: Additional metadata about the exchange
        """
        exchange = {
            "timestamp": datetime.now().isoformat(),
            "question": question,
            "answer": answer,
            "query_type": query_type or "unknown",
            "metadata": metadata or {}
        }
        
        self.history.append(exchange)
        
        # Keep only recent history
        if len(self.history) > self.max_history:
            self.history = self.history[-self.max_history:]
        
        # Update context with any relevant information
        self._update_context(exchange)

    def _update_context(self, exchange: Dict):
        """
        Update context based on new exchange.
        Useful for tracking entities discussed.
        """
        # Extract potential entities from question (e.g., movie names, actor names)
        # This is a simple implementation - can be enhanced
        metadata = exchange.get("metadata", {})
        
        if "entities" in metadata:
            self.context["last_entities"] = metadata["entities"]
        
        self.context["last_question_type"] = exchange.get("query_type")

    def get_context_string(self) -> str:
        """
        Get conversation context as a formatted string for the LLM.
        
        Returns:
            Formatted conversation history
        """
        if not self.history:
            return "No previous conversation."
        
        context_lines = ["Previous conversation:"]
        
        for i, exchange in enumerate(self.history[-5:], 1):  # Last 5 exchanges
            context_lines.append(f"Q{i}: {exchange['question']}")
            context_lines.append(f"A{i}: {exchange['answer']}")
        
        return "\n".join(context_lines)

    def get_last_entities(self) -> List[str]:
        """Get entities mentioned in the last exchange."""
        return self.context.get("last_entities", [])

    def get_last_query_type(self) -> str:
        """Get the type of the last query."""
        return self.context.get("last_query_type", "unknown")

    def clear(self):
        """Clear all conversation history."""
        self.history = []
        self.context = {}

    def get_history(self) -> List[Dict[str, str]]:
        """Get full conversation history."""
        return self.history.copy()

    def summarize(self) -> str:
        """
        Create a brief summary of the conversation so far.
        
        Returns:
            Summary string
        """
        if not self.history:
            return "No conversation yet."
        
        topics = set()
        for exchange in self.history:
            if "metadata" in exchange and "entities" in exchange["metadata"]:
                topics.update(exchange["metadata"]["entities"])
        
        summary = f"We've discussed {len(self.history)} questions so far."
        if topics:
            summary += f" Topics include: {', '.join(list(topics)[:5])}"
        
        return summary
