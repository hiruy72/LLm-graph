"""Script to add more complex relationships to the existing Neo4j Aura dataset."""
from neo4j import GraphDatabase
import os
from dotenv import load_dotenv

# Load credentials from .env
load_dotenv()
URI = os.getenv("NEO4J_URI")
USER = os.getenv("NEO4J_USER")
PASSWORD = os.getenv("NEO4J_PASSWORD")

def add_complex_relationships(tx):
    print("Adding WORKED_WITH (Actor-Actor) relationships...")
    tx.run("""
    MATCH (a1:Actor)-[:ACTED_IN]->(m:Movie)<-[:ACTED_IN]-(a2:Actor)
    WHERE elementId(a1) < elementId(a2)
    MERGE (a1)-[w:WORKED_WITH]->(a2)
    ON CREATE SET w.movies = [m.title], w.count = 1
    ON MATCH SET w.movies = 
        CASE WHEN NOT m.title IN w.movies THEN w.movies + m.title ELSE w.movies END,
        w.count = w.count + 1
    """)

    print("Adding FREQUENT_COLLABORATOR (Director-Actor) relationships...")
    tx.run("""
    MATCH (d:Director)-[:DIRECTED]->(m:Movie)<-[:ACTED_IN]-(a:Actor)
    WITH d, a, count(m) AS collab_count, collect(m.title) AS movies
    WHERE collab_count >= 1
    MERGE (d)-[f:FREQUENT_COLLABORATOR]->(a)
    SET f.count = collab_count, f.movies = movies
    """)

    print("Adding SEQUEL_TO/FOLLOWS relationships (mocking up timelines)...")
    # For now, let's just make a relationship based on release years by the same director
    tx.run("""
    MATCH (d:Director)-[:DIRECTED]->(m1:Movie), (d)-[:DIRECTED]->(m2:Movie)
    WHERE m1.year < m2.year
    MERGE (m1)-[f:FOLLOWED_BY]->(m2)
    SET f.director = d.name, f.years_between = m2.year - m1.year
    """)

    print("Adding KNOWS relationships (based on same country)...")
    tx.run("""
    MATCH (a1:Actor)-[:NATIONALITY]->(c:Country)<-[:NATIONALITY]-(a2:Actor)
    WHERE elementId(a1) < elementId(a2)
    MERGE (a1)-[k:COMPATRIOT_OF]->(a2)
    SET k.country = c.name
    """)
    
    print("Adding TOP_RATED_IN (Actor-Genre) preferences...")
    tx.run("""
    MATCH (a:Actor)-[:ACTED_IN]->(m:Movie)-[:IN_GENRE]->(g:Genre)
    WITH a, g, count(m) AS genre_count
    WHERE genre_count >= 1
    MERGE (a)-[p:PREFERS_GENRE]->(g)
    SET p.count = genre_count
    """)

if __name__ == "__main__":
    print(f"Connecting to {URI}...")
    driver = GraphDatabase.driver(URI, auth=(USER, PASSWORD))
    try:
        with driver.session() as session:
            session.execute_write(add_complex_relationships)
            print("\nSuccessfully added complex relationships!")
            
            print("\nSummary of new relationships:")
            res = session.run("""
                MATCH ()-[r]->() 
                WHERE type(r) IN ['WORKED_WITH', 'FREQUENT_COLLABORATOR', 'FOLLOWED_BY', 'COMPATRIOT_OF', 'PREFERS_GENRE']
                RETURN type(r) as type, count(r) as count
            """).data()
            for row in res:
                print(f"  {row['type']}: {row['count']}")
    except Exception as e:
        print(f"Error enriching graph: {e}")
    finally:
        driver.close()
