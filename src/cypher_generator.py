"""
Cypher query generation and validation using Gemini.
"""
from langchain_google_genai import ChatGoogleGenerativeAI
from config.settings import GEMINI_API_KEY, CONFIDENCE_THRESHOLD
import json
from typing import Dict, Tuple, Any


class CypherGenerator:
    """Generates Cypher queries from natural language using Gemini."""

    def __init__(self, schema: str):
        """
        Initialize the Cypher generator.
        
        Args:
            schema: Neo4j database schema as a formatted string
        """
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash",
            google_api_key=GEMINI_API_KEY,
            temperature=0.0
        )
        self.schema = schema

    def generate_cypher(self, question: str, conversation_history: str = "") -> str:
        """
        Generate a Cypher query from a natural language question.
        
        Args:
            question: Natural language question
            conversation_history: Previous conversation context
            
        Returns:
            Generated Cypher query string
        """
        system_prompt = f"""You are an expert at converting natural language questions into Cypher queries for Neo4j.

{self.schema}

IMPORTANT RULES:
1. Always use the exact node labels and relationship types from the schema above
2. Node labels and property names are case-sensitive - use exact casing from schema
3. Relationship directions matter: (p:Person)-[:ACTED_IN]->(m:Movie) is different from (m:Movie)-[:ACTED_IN]->(p:Person)
4. Always include a RETURN clause with the data the user is asking for
5. Use MATCH to find patterns, WHERE for filtering
6. For recommendations or similarity, indicate that you might need vector search approach
7. Keep queries efficient and well-structured

Question: {question}

{f"Conversation Context: {conversation_history}" if conversation_history else ""}

Generate ONLY the Cypher query, no explanation. Start with MATCH and end with RETURN.
If you cannot express this in pure graph traversal, respond with exactly: VECTOR_SEARCH_NEEDED"""

        response = self.llm.invoke(system_prompt)
        return response.content.strip()


class CypherValidator:
    """Validates and scores Cypher queries for correctness."""

    def __init__(self, schema: str):
        """
        Initialize the Cypher validator.
        
        Args:
            schema: Neo4j database schema as a formatted string
        """
        self.llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash",
            google_api_key=GEMINI_API_KEY,
            temperature=0.0
        )
        self.schema = schema

    def validate_query(self, cypher_query: str, original_question: str) -> Tuple[float, Dict[str, Any]]:
        """
        Validate a Cypher query and score its correctness.
        
        Args:
            cypher_query: The Cypher query to validate
            original_question: The original question for context
            
        Returns:
            Tuple of (confidence_score, validation_details)
        """
        validation_prompt = f"""You are a Cypher query validator. Analyze this query for correctness.

{self.schema}

Original Question: {original_question}

Query to Validate:
{cypher_query}

Evaluate the query on these criteria:
1. Does it use the correct node labels and relationship types from the schema?
2. Are the relationship directions correct?
3. Does it have a proper RETURN clause?
4. Will it actually answer the original question?
5. Are there any syntax errors?

Respond with a JSON object like this (and ONLY this JSON):
{{
    "score": 0.85,
    "is_valid": true,
    "issues": ["minor issue 1"],
    "explanation": "Query looks good...",
    "suggested_fix": null
}}

The score should be between 0 and 1.
- 0.9+: Query is definitely correct
- 0.7-0.89: Query is mostly correct, minor issues possible
- 0.4-0.69: Query has issues but might be fixable
- Below 0.4: Query is fundamentally wrong"""

        response = self.llm.invoke(validation_prompt)
        
        try:
            # Parse JSON response
            response_text = response.content.strip()
            # Find JSON in response
            import json
            start_idx = response_text.find('{')
            end_idx = response_text.rfind('}') + 1
            json_str = response_text[start_idx:end_idx]
            
            validation_data = json.loads(json_str)
            
            return (
                validation_data.get("score", 0.0),
                {
                    "is_valid": validation_data.get("is_valid", False),
                    "issues": validation_data.get("issues", []),
                    "explanation": validation_data.get("explanation", ""),
                    "suggested_fix": validation_data.get("suggested_fix")
                }
            )
        except Exception as e:
            return (0.0, {
                "is_valid": False,
                "issues": [f"Validation parsing error: {str(e)}"],
                "explanation": str(e),
                "suggested_fix": None
            })

    def auto_correct(self, cypher_query: str, issues: list, original_question: str) -> str:
        """
        Attempt to auto-correct a problematic query.
        
        Args:
            cypher_query: The problematic query
            issues: List of identified issues
            original_question: The original question
            
        Returns:
            Corrected Cypher query
        """
        correction_prompt = f"""You are a Cypher query corrector. Fix this query.

{self.schema}

Original Question: {original_question}

Problematic Query:
{cypher_query}

Issues Identified:
{json.dumps(issues)}

Generate a corrected Cypher query that:
1. Uses correct node labels and relationship types from the schema
2. Has proper relationship directions
3. Includes a proper RETURN clause
4. Actually answers the question

Respond with ONLY the corrected Cypher query. No explanation."""

        response = self.llm.invoke(correction_prompt)
        return response.content.strip()
