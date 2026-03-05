"""
Vector embedding generation and hybrid search.
"""
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from config.settings import GEMINI_API_KEY, VECTOR_SIMILARITY_THRESHOLD, MAX_RESULTS
from typing import List, Dict, Any, Tuple
import json


class EmbeddingManager:
    """Manages embedding generation and vector search."""

    def __init__(self):
        """Initialize the embedding model."""
        self.embeddings = GoogleGenerativeAIEmbeddings(
            model="models/embedding-001",
            google_api_key=GEMINI_API_KEY
        )

    def generate_embedding(self, text: str) -> List[float]:
        """
        Generate an embedding vector for text.
        
        Args:
            text: Text to embed
            
        Returns:
            List of floats representing the embedding vector
        """
        try:
            embedding = self.embeddings.embed_query(text)
            return embedding
        except Exception as e:
            raise ValueError(f"Error generating embedding: {str(e)}")

    def generate_documents_embedding(self, texts: List[str]) -> List[List[float]]:
        """
        Generate embedding vectors for multiple documents.
        
        Args:
            texts: List of texts to embed
            
        Returns:
            List of embedding vectors
        """
        try:
            embeddings = self.embeddings.embed_documents(texts)
            return embeddings
        except Exception as e:
            raise ValueError(f"Error generating embeddings: {str(e)}")


class HybridSearcher:
    """Handles hybrid search combining vector and graph traversal."""

    def __init__(self, neo4j_connector, embedding_manager):
        """
        Initialize hybrid searcher.
        
        Args:
            neo4j_connector: Neo4j connection handler
            embedding_manager: Embedding generation manager
        """
        self.neo4j = neo4j_connector
        self.embeddings = embedding_manager

    def hybrid_search(
        self,
        semantic_query: str,
        graph_filter_cypher: str = None,
        top_k: int = MAX_RESULTS,
        min_similarity: float = VECTOR_SIMILARITY_THRESHOLD
    ) -> List[Dict[str, Any]]:
        """
        Perform hybrid search: vector search + graph filtering.
        
        Args:
            semantic_query: Natural language semantic query (e.g., "dark psychological thrillers")
            graph_filter_cypher: Optional Cypher fragment for additional filtering
            top_k: Number of results to return
            min_similarity: Minimum similarity score
            
        Returns:
            List of results matching both semantic and structural criteria
        """
        try:
            # Step 1: Vector search for semantic similarity
            query_vector = self.generate_embedding(semantic_query)
            vector_results = self.neo4j.vector_search(
                query_vector=query_vector,
                top_k=top_k,
                min_score=min_similarity
            )
            
            if isinstance(vector_results, dict) and "error" in vector_results:
                return vector_results
            
            # Step 2: If graph filter provided, apply it
            if graph_filter_cypher and vector_results:
                filtered_results = []
                for movie in vector_results:
                    # Add graph filtering logic here if needed
                    filtered_results.append(movie)
                return filtered_results
            
            return vector_results
        except Exception as e:
            return {"error": f"Hybrid search failed: {str(e)}"}

    def generate_embedding(self, text: str) -> List[float]:
        """Generate embedding for query text."""
        return self.embeddings.generate_embedding(text)

    def semantic_search(
        self,
        query: str,
        top_k: int = MAX_RESULTS,
        min_similarity: float = VECTOR_SIMILARITY_THRESHOLD
    ) -> List[Dict[str, Any]]:
        """
        Pure vector-based semantic search.
        
        Args:
            query: Semantic search query
            top_k: Number of results
            min_similarity: Minimum similarity threshold
            
        Returns:
            List of semantically similar items
        """
        try:
            query_vector = self.generate_embedding(query)
            return self.neo4j.vector_search(
                query_vector=query_vector,
                top_k=top_k,
                min_score=min_similarity
            )
        except Exception as e:
            return {"error": f"Semantic search failed: {str(e)}"}
