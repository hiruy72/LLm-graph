"""
Neo4j connection and schema management.
"""
from neo4j import AsyncGraphDatabase, GraphDatabase
from config.settings import NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD
import json
from typing import Dict, List, Any


class Neo4jConnector:
    """Manages Neo4j connection and schema operations."""

    def __init__(self):
        """Initialize Neo4j driver."""
        self.driver = GraphDatabase.driver(
            NEO4J_URI,
            auth=(NEO4J_USER, NEO4J_PASSWORD),
            connection_timeout=10
        )

    def close(self):
        """Close the driver connection."""
        if self.driver:
            self.driver.close()

    def get_schema(self) -> str:
        """
        Retrieve the database schema including node labels, 
        relationship types, and properties.
        """
        with self.driver.session() as session:
            # Get node labels
            labels_query = "CALL db.labels()"
            labels = session.run(labels_query).data()
            
            # Get relationship types
            rel_query = "CALL db.relationshipTypes()"
            rel_types = session.run(rel_query).data()
            
            # Get sample properties for each label
            schema_info = {"labels": [], "relationships": []}
            
            for label_data in labels:
                label = label_data.get("label")
                try:
                    # Get sample node to understand properties
                    props_query = f"MATCH (n:{label}) RETURN keys(n) as props LIMIT 1"
                    props = session.run(props_query).data()
                    schema_info["labels"].append({
                        "name": label,
                        "properties": props[0].get("props", []) if props else []
                    })
                except:
                    schema_info["labels"].append({"name": label, "properties": []})
            
            for rel_data in rel_types:
                rel = rel_data.get("relationshipType")
                schema_info["relationships"].append({"type": rel})
            
            return self._format_schema(schema_info)

    def _format_schema(self, schema_info: Dict[str, Any]) -> str:
        """Format schema information as a readable string for Gemini."""
        schema_str = "Neo4j Graph Database Schema:\n\n"
        
        schema_str += "Node Labels:\n"
        for label in schema_info.get("labels", []):
            schema_str += f"- {label['name']}: "
            if label.get("properties"):
                schema_str += f"Properties - {', '.join(label['properties'])}\n"
            else:
                schema_str += "Properties unknown\n"
        
        schema_str += "\nRelationship Types:\n"
        for rel in schema_info.get("relationships", []):
            schema_str += f"- {rel['type']}\n"
        
        return schema_str

    def execute_cypher(self, query: str, params: Dict[str, Any] = None) -> List[Dict]:
        """
        Execute a Cypher query against Neo4j.
        
        Args:
            query: Cypher query string
            params: Query parameters
            
        Returns:
            List of result dictionaries
        """
        try:
            with self.driver.session() as session:
                result = session.run(query, params or {})
                return [record.data() for record in result]
        except Exception as e:
            return {"error": str(e)}

    def get_vector_index_status(self) -> Dict[str, Any]:
        """Check if vector index exists on Movie nodes."""
        try:
            with self.driver.session() as session:
                query = "SHOW INDEXES"
                result = session.run(query).data()
                
                for index in result:
                    if "embedding" in str(index).lower():
                        return {"exists": True, "index": index}
                
                return {"exists": False, "index": None}
        except Exception as e:
            return {"exists": False, "error": str(e)}

    def create_vector_index(self) -> bool:
        """Create vector index for movie embeddings if it doesn't exist."""
        try:
            status = self.get_vector_index_status()
            if status.get("exists"):
                print("Vector index already exists")
                return True
            
            with self.driver.session() as session:
                # Check if embedding property exists
                create_query = """
                CREATE VECTOR INDEX movie_embeddings IF NOT EXISTS
                FOR (m:Movie) ON m.embedding
                OPTIONS { indexConfig: {
                    `vector.dimensions`: 768,
                    `vector.similarity_function`: 'cosine'
                }}
                """
                try:
                    session.run(create_query)
                    print("Vector index created successfully")
                    return True
                except:
                    # Fallback: if index creation fails, it might already exist
                    print("Vector index creation attempted (may already exist)")
                    return True
        except Exception as e:
            print(f"Error creating vector index: {e}")
            return False

    def vector_search(self, query_vector: List[float], top_k: int = 5, min_score: float = 0.7) -> List[Dict]:
        """
        Perform vector similarity search on movies.
        
        Args:
            query_vector: Embedding vector for the query
            top_k: Number of top results to return
            min_score: Minimum similarity score threshold
            
        Returns:
            List of similar movies with scores
        """
        try:
            with self.driver.session() as session:
                query = """
                CALL db.index.vector.queryNodes('movie_embeddings', $k, $queryVector)
                YIELD node AS movie, score
                WHERE score > $minScore
                RETURN movie.title AS title, movie.plot AS plot, score
                ORDER BY score DESC
                """
                result = session.run(
                    query,
                    k=top_k,
                    queryVector=query_vector,
                    minScore=min_score
                )
                return [record.data() for record in result]
        except Exception as e:
            return {"error": f"Vector search failed: {str(e)}"}
