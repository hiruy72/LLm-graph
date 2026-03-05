"""Inspect the Neo4j Aura cloud database."""
from neo4j import GraphDatabase

URI = "neo4j+s://de650ef1.databases.neo4j.io"
AUTH = ("de650ef1", "uk39ojSkmI57z6C4u68zVaV5XRORz0JxAWqvods3kZ0")

d = GraphDatabase.driver(URI, auth=AUTH)
with d.session() as s:
    # Node labels
    labels = s.run("CALL db.labels()").data()
    print("=== Node Labels ===")
    for l in labels:
        print(l)

    # Relationship types
    rels = s.run("CALL db.relationshipTypes()").data()
    print("\n=== Relationship Types ===")
    for r in rels:
        print(r)

    # Node counts per label
    print("\n=== Node Counts ===")
    for l in labels:
        name = l.get("label")
        count = s.run(f"MATCH (n:`{name}`) RETURN count(n) as cnt").data()
        print(f"  {name}: {count[0]['cnt']}")

    # Relationship counts
    print("\n=== Relationship Counts ===")
    for r in rels:
        name = r.get("relationshipType")
        count = s.run(f"MATCH ()-[r:`{name}`]->() RETURN count(r) as cnt").data()
        print(f"  {name}: {count[0]['cnt']}")

    # Sample data per label
    print("\n=== Sample Data ===")
    for l in labels:
        name = l.get("label")
        sample = s.run(f"MATCH (n:`{name}`) RETURN n LIMIT 3").data()
        print(f"\n--- {name} (sample) ---")
        for row in sample:
            print(f"  {dict(row['n'])}")

d.close()
