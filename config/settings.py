"""
Configuration settings for the NL-to-KG system.
"""
import os
from dotenv import load_dotenv

load_dotenv()

# Neo4j Configuration
NEO4J_URI = os.getenv("NEO4J_URI")
NEO4J_USER = os.getenv("NEO4J_USER")
NEO4J_PASSWORD = os.getenv("NEO4J_PASSWORD")

# Google Gemini API
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# System Settings
CONFIDENCE_THRESHOLD = float(os.getenv("CONFIDENCE_THRESHOLD", "0.7"))
QUERY_TIMEOUT = int(os.getenv("QUERY_TIMEOUT", "30"))
VECTOR_SIMILARITY_THRESHOLD = 0.7
MAX_RESULTS = 10

# Validation
VALID_RETRIEVAL_STRATEGIES = ["graph_traversal", "vector_search", "hybrid_search", "agent"]
