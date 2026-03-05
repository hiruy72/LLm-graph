"""Full dump of the Neo4j Aura cloud database."""
from neo4j import GraphDatabase

URI = "neo4j+s://de650ef1.databases.neo4j.io"
AUTH = ("de650ef1", "uk39ojSkmI57z6C4u68zVaV5XRORz0JxAWqvods3kZ0")

d = GraphDatabase.driver(URI, auth=AUTH)
with d.session() as s:
    # All movies
    print("=== ALL MOVIES ===")
    for r in s.run("MATCH (m:Movie) RETURN m.title AS title, m.year AS year ORDER BY m.year").data():
        print(f"  {r['title']} ({r['year']})")

    # All actors
    print("\n=== ALL ACTORS ===")
    for r in s.run("MATCH (a:Actor) RETURN a.name AS name, a.dob AS dob").data():
        print(f"  {r['name']} (dob: {r['dob']})")

    # All directors
    print("\n=== ALL DIRECTORS ===")
    for r in s.run("MATCH (d:Director) RETURN d.name AS name").data():
        print(f"  {r['name']}")

    # All genres
    print("\n=== ALL GENRES ===")
    for r in s.run("MATCH (g:Genre) RETURN g.name AS name").data():
        print(f"  {r['name']}")

    # All studios
    print("\n=== ALL STUDIOS ===")
    for r in s.run("MATCH (st:Studio) RETURN st.name AS name").data():
        print(f"  {r['name']}")

    # All countries
    print("\n=== ALL COUNTRIES ===")
    for r in s.run("MATCH (c:Country) RETURN c.name AS name").data():
        print(f"  {r['name']}")

    # All roles
    print("\n=== ALL ROLES ===")
    for r in s.run("MATCH (r:Role) RETURN r.name AS name").data():
        print(f"  {r['name']}")

    # All existing relationships with details
    print("\n=== ALL ACTED_IN ===")
    for r in s.run("MATCH (a:Actor)-[r:ACTED_IN]->(m:Movie) RETURN a.name AS actor, m.title AS movie").data():
        print(f"  {r['actor']} -> {r['movie']}")

    print("\n=== ALL DIRECTED ===")
    for r in s.run("MATCH (d:Director)-[r:DIRECTED]->(m:Movie) RETURN d.name AS director, m.title AS movie").data():
        print(f"  {r['director']} -> {r['movie']}")

    print("\n=== ALL PRODUCED ===")
    for r in s.run("MATCH (st:Studio)-[r:PRODUCED]->(m:Movie) RETURN st.name AS studio, m.title AS movie").data():
        print(f"  {r['studio']} -> {r['movie']}")

    print("\n=== ALL IN_GENRE ===")
    for r in s.run("MATCH (m:Movie)-[r:IN_GENRE]->(g:Genre) RETURN m.title AS movie, g.name AS genre").data():
        print(f"  {r['movie']} -> {r['genre']}")

    print("\n=== ALL NATIONALITY ===")
    for r in s.run("MATCH (a)-[r:NATIONALITY]->(c:Country) RETURN labels(a) AS type, a.name AS name, c.name AS country").data():
        print(f"  {r['name']} ({r['type']}) -> {r['country']}")

    print("\n=== ALL HAS_ROLE ===")
    for r in s.run("MATCH (a:Actor)-[r:HAS_ROLE]->(role:Role) RETURN a.name AS actor, role.name AS role").data():
        print(f"  {r['actor']} -> {r['role']}")

    print("\n=== ALL RELEASED_IN ===")
    for r in s.run("MATCH (m:Movie)-[r:RELEASED_IN]->(y:Year) RETURN m.title AS movie, y.name AS year").data():
        print(f"  {r['movie']} -> {r['year']}")

d.close()
