"""
Agent for handling complex multi-step questions.
"""
from langchain_google_genai import ChatGoogleGenerativeAI
from config.settings import GEMINI_API_KEY
from typing import Dict, List, Any, Tuple
import json


class QueryAgent:
    """
    Agent that decomposes complex questions into multiple steps.
    Uses ReAct (Reasoning + Acting) loop for multi-step reasoning.
    """

    def __init__(self, neo4j_connector, schema: str):
        """
        Initialize the agent.
        
        Args:
            neo4j_connector: Neo4j connection handler
            schema: Database schema for prompting
        """
        self.neo4j = neo4j_connector
        self.schema = schema
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash",
            google_api_key=GEMINI_API_KEY,
            temperature=0.3
        )
        self.max_iterations = 10
        self.action_history: List[Dict] = []

    def decompose_question(self, question: str) -> List[str]:
        """
        Decompose a complex question into sub-questions.
        
        Args:
            question: Complex multi-step question
            
        Returns:
            List of sub-questions to answer
        """
        decomposition_prompt = f"""Analyze this complex question and break it into logical sub-questions.

Original Question: {question}

Think about what information needs to be gathered step by step.
Respond with a JSON object like this:
{{
    "is_complex": true,
    "reasoning": "explanation of complexity",
    "sub_questions": [
        "sub-question 1",
        "sub-question 2"
    ],
    "strategy": "Description of how to approach this"
}}

If the question is simple (can be answered with one query), set is_complex to false."""

        response = self.llm.invoke(decomposition_prompt)
        
        try:
            response_text = response.content.strip()
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            json_str = response_text[start_idx:end_idx]
            
            decomposition = json.loads(json_str)
            
            if decomposition.get("is_complex", False):
                return decomposition.get("sub_questions", [])
            else:
                return [question]
        except Exception as e:
            # Fallback: treat as single question
            return [question]

    def execute_react_loop(self, question: str, context: str = "") -> Dict[str, Any]:
        """
        Execute the ReAct loop for complex reasoning.
        
        Args:
            question: The question to answer
            context: Conversation context
            
        Returns:
            Final answer and execution trace
        """
        self.action_history = []
        
        react_prompt = f"""You are an AI agent solving a complex question about a Neo4j movie database.
You have access to two tools:
1. CypherExecutor - Execute Cypher queries and get results
2. Analyzer - Analyze data and draw conclusions

{self.schema}

IMPORTANT: When you use CypherExecutor, format it exactly like this:
Thought: [Your reasoning]
Action: CypherExecutor
Input: [CYPHER_QUERY]

Then I will provide you with the result.

Question: {question}
{f"Context: {context}" if context else ""}

Start reasoning through this step by step. First, decide what you need to find out."""

        thought_count = 0
        final_answer = None

        response = self.llm.invoke(react_prompt)
        reasoning = response.content
        
        # Parse the reasoning for actions
        thoughts = self._parse_thoughts(reasoning)
        
        # Execute identified actions
        for i, thought in enumerate(thoughts[:self.max_iterations]):
            if "Action: CypherExecutor" in thought and "Input:" in thought:
                cypher_query = self._extract_cypher(thought)
                
                if cypher_query:
                    try:
                        results = self.neo4j.execute_cypher(cypher_query)
                        
                        self.action_history.append({
                            "iteration": i + 1,
                            "thought": thought,
                            "action": "CypherExecutor",
                            "query": cypher_query,
                            "results": results
                        })
                    except Exception as e:
                        self.action_history.append({
                            "iteration": i + 1,
                            "thought": thought,
                            "action": "CypherExecutor",
                            "query": cypher_query,
                            "error": str(e)
                        })
        
        # Synthesize final answer from collected data
        final_answer = self._synthesize_answer(question, self.action_history)
        
        return {
            "question": question,
            "final_answer": final_answer,
            "reasoning_trace": reasoning,
            "action_history": self.action_history,
            "iterations": len(self.action_history)
        }

    def _parse_thoughts(self, text: str) -> List[str]:
        """Extract thought/action sequences from LLM output."""
        thoughts = []
        current_thought = []
        
        lines = text.split('\n')
        for line in lines:
            current_thought.append(line)
            if "Input:" in line:
                thoughts.append('\n'.join(current_thought))
                current_thought = []
        
        return thoughts

    def _extract_cypher(self, thought_block: str) -> str:
        """Extract Cypher query from a thought block."""
        try:
            if "Input:" in thought_block:
                start = thought_block.find("Input:") + 6
                # Find the query (between Input: and the next line that starts with Action/Thought)
                lines = thought_block[start:].split('\n')
                query_lines = []
                
                for line in lines:
                    stripped = line.strip()
                    if not stripped or stripped.startswith(('Thought:', 'Action:', 'Result:')):
                        break
                    if stripped:
                        query_lines.append(stripped)
                
                return ' '.join(query_lines)
        except:
            pass
        
        return None

    def _synthesize_answer(self, original_question: str, action_history: List[Dict]) -> str:
        """Synthesize a final answer from collected data."""
        if not action_history:
            return "I was unable to find an answer to your question."
        
        # Collect all results
        all_results = []
        for action in action_history:
            if "results" in action and action["results"]:
                all_results.append(action["results"])
        
        # Ask Gemini to synthesize
        synthesis_prompt = f"""Based on the following data collected from a Neo4j database, provide a clear answer to the original question.

Original Question: {original_question}

Data Collected:
{json.dumps(all_results, indent=2)}

Provide a natural language answer that:
1. Directly answers the question
2. Integrates data from multiple sources if applicable
3. Is clear and conversational"""

        response = self.llm.invoke(synthesis_prompt)
        return response.content.strip()

    def can_handle_complex_question(self, question: str) -> bool:
        """Determine if this question requires multi-step reasoning."""
        indicators = ['compare', 'relationship', 'connected', 'chains', 'paths', 'both', 'multiple']
        question_lower = question.lower()
        
        return any(indicator in question_lower for indicator in indicators)
