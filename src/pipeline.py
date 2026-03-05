"""
Main pipeline orchestrator - coordinates all components.
"""
from src.neo4j_connector import Neo4jConnector
from src.cypher_generator import CypherGenerator, CypherValidator
from src.embedding_manager import EmbeddingManager, HybridSearcher
from src.memory import ConversationMemory
from src.agent import QueryAgent
from src.question_classifier import QuestionClassifier
from src.ambiguity_handler import AmbiguityDetector
from langchain_google_genai import ChatGoogleGenerativeAI
from config.settings import GEMINI_API_KEY, CONFIDENCE_THRESHOLD
from typing import Dict, Any
import json


class NLToKGQuerySystem:
    """
    Main system that converts natural language to knowledge graph queries.
    Orchestrates all components: Neo4j, Gemini, LangChain, embeddings, agents.
    """

    def __init__(self):
        """Initialize the complete system."""
        print("[SYSTEM] Initializing NL-to-KG Query System...")
        
        # Connect to Neo4j
        self.neo4j = Neo4jConnector()
        print("[NEO4J] Connected to database")
        
        # Get schema
        self.schema = self.neo4j.get_schema()
        print("[SCHEMA] Retrieved database schema")
        
        # Initialize components
        self.cypher_generator = CypherGenerator(self.schema)
        self.cypher_validator = CypherValidator(self.schema)
        self.embedding_manager = EmbeddingManager()
        self.hybrid_searcher = HybridSearcher(self.neo4j, self.embedding_manager)
        self.memory = ConversationMemory()
        self.agent = QueryAgent(self.neo4j, self.schema)
        self.question_classifier = QuestionClassifier()
        self.ambiguity_detector = AmbiguityDetector()
        
        # Answer generation LLM
        self.answer_llm = ChatGoogleGenerativeAI(
            model="gemini-2.0-flash",
            google_api_key=GEMINI_API_KEY,
            temperature=0.2
        )
        
        # System state
        self.verbose = True
        
        # Setup vector index
        self._setup_vector_index()
        
        print("[SYSTEM] Initialization complete!\n")

    def _setup_vector_index(self):
        """Setup vector index for embeddings."""
        try:
            self.neo4j.create_vector_index()
        except Exception as e:
            if self.verbose:
                print(f"[WARNING] Vector index setup skipped: {e}")

    def process_question(self, question: str, retry_on_failure: bool = True) -> Dict[str, Any]:
        """
        Process a natural language question end-to-end.
        
        Args:
            question: Natural language question from user
            retry_on_failure: Whether to auto-correct and retry failed queries
            
        Returns:
            Dictionary containing answer, query details, and metadata
        """
        if self.verbose:
            print(f"\n{'='*60}")
            print(f"[USER] {question}")
            print(f"{'='*60}\n")
        
        # Check for ambiguity
        ambiguity_result = self.ambiguity_detector.detect_ambiguity(question)
        if ambiguity_result["is_ambiguous"]:
            if self.verbose:
                print(f"[AMBIGUITY] Detected ambiguity: {ambiguity_result['reason']}")
            
            self.memory.add_exchange(
                question=question,
                answer=ambiguity_result["clarification_question"],
                query_type="ambiguity_detection"
            )
            
            return {
                "status": "ambiguous",
                "answer": ambiguity_result["clarification_question"],
                "type": "ambiguity_detection"
            }
        
        # Classify the question
        context = self.memory.get_context_string()
        question_type = self.question_classifier.classify(
            question,
            context
        )
        
        if self.verbose:
            print(f"[CLASSIFICATION] Question Type: {question_type}")
        
        # Route to appropriate handler
        if question_type == "complex_multi_step":
            return self._handle_complex_question(question)
        elif question_type == "vector_search":
            return self._handle_vector_search(question)
        elif question_type == "hybrid_search":
            return self._handle_hybrid_search(question)
        else:  # graph_traversal
            return self._handle_graph_traversal(question, retry_on_failure)

    def _handle_graph_traversal(self, question: str, retry_on_failure: bool = True) -> Dict[str, Any]:
        """Handle Type 1: Explicit Relationship Questions."""
        if self.verbose:
            print("[HANDLER] Using Graph Traversal approach\n")
        
        # Get context
        context = self.memory.get_context_string()
        
        # Step 1: Generate Cypher
        if self.verbose:
            print("[GENERATION] Generating Cypher query...")
        
        cypher_query = self.cypher_generator.generate_cypher(question, context)
        
        if self.verbose:
            print(f"[GENERATED QUERY] {cypher_query}\n")
        
        # Step 2: Validate Cypher
        if self.verbose:
            print("[VALIDATION] Validating Cypher query...")
        
        confidence_score, validation_details = self.cypher_validator.validate_query(
            cypher_query, question
        )
        
        if self.verbose:
            print(f"[VALIDATION SCORE] {confidence_score:.2f}")
            print(f"[ISSUES] {validation_details.get('issues', [])}\n")
        
        # Step 3: Check confidence and retry if needed
        if confidence_score < CONFIDENCE_THRESHOLD:
            if retry_on_failure and validation_details.get("suggested_fix"):
                if self.verbose:
                    print("[RETRY] Auto-correcting query...\n")
                
                cypher_query = self.cypher_validator.auto_correct(
                    cypher_query,
                    validation_details.get("issues", []),
                    question
                )
                
                if self.verbose:
                    print(f"[CORRECTED QUERY] {cypher_query}\n")
                
                # Re-validate
                confidence_score, validation_details = self.cypher_validator.validate_query(
                    cypher_query, question
                )
                
                if self.verbose:
                    print(f"[NEW VALIDATION SCORE] {confidence_score:.2f}\n")
            else:
                if self.verbose:
                    print("[ABORT] Confidence too low, asking for clarification\n")
                
                clarification = self._generate_clarification(question)
                self.memory.add_exchange(
                    question=question,
                    answer=clarification,
                    query_type="low_confidence"
                )
                
                return {
                    "status": "low_confidence",
                    "answer": clarification,
                    "confidence": confidence_score,
                    "type": "graph_traversal"
                }
        
        # Step 4: Execute Cypher
        if self.verbose:
            print("[EXECUTION] Executing Cypher on Neo4j...")
        
        try:
            results = self.neo4j.execute_cypher(cypher_query)
            
            if isinstance(results, dict) and "error" in results:
                if self.verbose:
                    print(f"[ERROR] Query execution failed: {results['error']}\n")
                
                return {
                    "status": "execution_error",
                    "answer": f"Query execution failed: {results['error']}",
                    "query": cypher_query,
                    "type": "graph_traversal"
                }
            
            if self.verbose:
                print(f"[RESULTS] Got {len(results) if isinstance(results, list) else '?'} results\n")
        except Exception as e:
            if self.verbose:
                print(f"[ERROR] {str(e)}\n")
            
            return {
                "status": "execution_error",
                "answer": f"Query execution error: {str(e)}",
                "type": "graph_traversal"
            }
        
        # Step 5: Generate natural language answer
        if self.verbose:
            print("[ANSWER GENERATION] Converting results to natural language...")
        
        answer = self._generate_answer(question, results, cypher_query)
        
        if self.verbose:
            print(f"[ANSWER] {answer}\n")
        
        # Store in memory
        self.memory.add_exchange(
            question=question,
            answer=answer,
            query_type="graph_traversal",
            metadata={
                "cypher_query": cypher_query,
                "confidence": confidence_score,
                "result_count": len(results) if isinstance(results, list) else 0
            }
        )
        
        return {
            "status": "success",
            "answer": answer,
            "query": cypher_query,
            "results": results,
            "confidence": confidence_score,
            "type": "graph_traversal"
        }

    def _handle_vector_search(self, question: str) -> Dict[str, Any]:
        """Handle Type 2: Similarity and Recommendation Questions."""
        if self.verbose:
            print("[HANDLER] Using Vector Search approach\n")
        
        if self.verbose:
            print("[SEARCH] Performing semantic search...")
        
        try:
            results = self.hybrid_searcher.semantic_search(question)
            
            if isinstance(results, dict) and "error" in results:
                return {
                    "status": "search_error",
                    "answer": f"Vector search failed: {results['error']}",
                    "type": "vector_search"
                }
            
            if self.verbose:
                print(f"[RESULTS] Found {len(results) if isinstance(results, list) else 0} similar items\n")
            
            answer = self._generate_answer(question, results, None)
            
            if self.verbose:
                print(f"[ANSWER] {answer}\n")
            
            self.memory.add_exchange(
                question=question,
                answer=answer,
                query_type="vector_search",
                metadata={"result_count": len(results) if isinstance(results, list) else 0}
            )
            
            return {
                "status": "success",
                "answer": answer,
                "results": results,
                "type": "vector_search"
            }
        except Exception as e:
            if self.verbose:
                print(f"[ERROR] {str(e)}\n")
            
            return {
                "status": "error",
                "answer": f"Search failed: {str(e)}",
                "type": "vector_search"
            }

    def _handle_hybrid_search(self, question: str, graph_filter: str = None) -> Dict[str, Any]:
        """Handle hybrid: vector search + graph traversal."""
        if self.verbose:
            print("[HANDLER] Using Hybrid Search approach\n")
        
        try:
            results = self.hybrid_searcher.hybrid_search(
                semantic_query=question,
                graph_filter_cypher=graph_filter
            )
            
            if isinstance(results, dict) and "error" in results:
                return {
                    "status": "hybrid_error",
                    "answer": f"Hybrid search failed: {results['error']}",
                    "type": "hybrid_search"
                }
            
            answer = self._generate_answer(question, results, None)
            
            self.memory.add_exchange(
                question=question,
                answer=answer,
                query_type="hybrid_search"
            )
            
            return {
                "status": "success",
                "answer": answer,
                "results": results,
                "type": "hybrid_search"
            }
        except Exception as e:
            return {
                "status": "error",
                "answer": f"Hybrid search failed: {str(e)}",
                "type": "hybrid_search"
            }

    def _handle_complex_question(self, question: str) -> Dict[str, Any]:
        """Handle Type 3: Complex Multi-Step Questions."""
        if self.verbose:
            print("[HANDLER] Using Agent approach for multi-step reasoning\n")
        
        context = self.memory.get_context_string()
        result = self.agent.execute_react_loop(question, context)
        
        answer = result.get("final_answer", "Unable to synthesize answer")
        
        if self.verbose:
            print(f"[AGENT ITERATIONS] {result.get('iterations', 0)}")
            print(f"[ANSWER] {answer}\n")
        
        self.memory.add_exchange(
            question=question,
            answer=answer,
            query_type="agent",
            metadata={
                "iterations": result.get("iterations", 0)
            }
        )
        
        return {
            "status": "success",
            "answer": answer,
            "query_type": "agent",
            "type": "complex_multi_step",
            "reasoning_trace": result.get("reasoning_trace", ""),
            "iterations": result.get("iterations", 0)
        }

    def _generate_answer(self, question: str, results: Any, query: str = None) -> str:
        """
        Generate natural language answer from query results.
        
        Args:
            question: Original question
            results: Raw results from Neo4j or vector search
            query: Cypher query (if applicable)
            
        Returns:
            Natural language answer
        """
        answer_prompt = f"""Given the following question and database results, provide a clear, natural language answer.

Question: {question}

{f"Query Executed: {query}" if query else ""}

Results:
{json.dumps(results, indent=2, default=str)}

Provide a conversational answer that:
1. Directly addresses the question
2. Uses specific data from the results
3. Is clear and easy to understand
4. Avoids technical jargon

Answer:"""

        response = self.answer_llm.invoke(answer_prompt)
        return response.content.strip()

    def _generate_clarification(self, question: str) -> str:
        """Generate a clarification request for low-confidence queries."""
        clarify_prompt = f"""The user asked: "{question}"

I'm having trouble understanding the exact intent of this question. Ask a specific clarifying question to help me provide a better answer."""

        response = self.answer_llm.invoke(clarify_prompt)
        return response.content.strip()

    def show_conversation_summary(self):
        """Display conversation summary."""
        print("\n" + "="*60)
        print("CONVERSATION SUMMARY")
        print("="*60)
        print(self.memory.summarize())
        print(f"Total exchanges: {len(self.memory.get_history())}")

    def close(self):
        """Cleanup and close connections."""
        if self.neo4j:
            self.neo4j.close()
            print("[SYSTEM] Closed Neo4j connection")
