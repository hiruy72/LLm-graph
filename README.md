# NL-to-KG Query System

Natural language to Knowledge Graph query application. Accepts plain English questions, retrieves data from Neo4j, and returns human-friendly answers. Built with Google Gemini, LangChain, and Neo4j.

## Features

- **Graph Traversal**: Direct relationship queries ("Who acted in The Matrix?")
- **Vector Search**: Semantic similarity via 768-dim Gemini embeddings ("Movies similar to Inception")
- **Hybrid Search**: Combined semantic + structural queries
- **Agent Reasoning**: ReAct loop for multi-step questions ("Compare careers of actors from…")
- **Query Validation**: Confidence scoring (0–1.0) with auto-correction and retry
- **Conversation Memory**: Multi-turn dialogue with context awareness
- **Ambiguity Detection**: Asks for clarification on unclear questions

## Architecture

```
User Question → [Ambiguity Detector] → [Question Classifier]
  ├─ Graph Handler → Cypher → Validate → Execute → Answer
  ├─ Vector Handler → Embedding → Vector Search → Answer
  ├─ Hybrid Handler → Vector + Graph Filter → Answer
  └─ Agent Handler → Decompose → ReAct Loop → Synthesize
→ [Memory Manager] → User Answer
```

## Quick Start

```bash
pip install -r requirements.txt
cp .env.example .env   # Add NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD, GEMINI_API_KEY
python main.py          # Interactive mode
python demo.py          # Feature demo
python tests/test_system.py  # Run tests
```

## Usage Examples

**Graph Traversal**
```
You: Who acted in The Matrix?
System: Keanu Reeves, Laurence Fishburne, Carrie-Anne Moss, Hugo Weaving…
[Confidence: 0.92]
```

**Vector Search**
```
You: Find movies similar to Inception
System: Interstellar, The Prestige, Memento, Tenet — similar themes of complex narratives.
```

**Multi-Turn Conversation**
```
You: Who acted in Inception?
System: Leonardo DiCaprio, Marion Cotillard, Joseph Gordon-Levitt…
You: Which had the most successful career after that?
System: DiCaprio has had the most prominent career arc since 2009…
```

**Ambiguous Query**
```
You: Show me connections between people
System: Could you clarify — which people and what type of connections?
```

## Project Structure

```
src/
  pipeline.py            # Main orchestration
  neo4j_connector.py     # Neo4j connection & schema
  cypher_generator.py    # Cypher generation & validation
  embedding_manager.py   # Vector embeddings & hybrid search
  memory.py              # Conversation memory
  agent.py               # Multi-step reasoning (ReAct)
  question_classifier.py # Query type detection
  ambiguity_handler.py   # Ambiguity detection
tests/test_system.py     # Test suite (7 tests)
config/settings.py       # Configuration
main.py                  # Interactive entry point
demo.py                  # Feature demonstration
```

## Configuration

Set in `.env` or `config/settings.py`:

| Setting | Default | Description |
|---------|---------|-------------|
| `CONFIDENCE_THRESHOLD` | 0.7 | Min score to execute query |
| `VECTOR_SIMILARITY_THRESHOLD` | 0.7 | Min vector match score |
| `MAX_RESULTS` | 10 | Results per query |
| `QUERY_TIMEOUT` | 30 | Seconds |

## Dataset

Neo4j Movies dataset — nodes: `Movie`, `Person`, `Genre`; relationships: `ACTED_IN`, `DIRECTED`, `PRODUCED`, `WROTE`, `IN_GENRE`.

## Validation Examples

The system catches and auto-corrects:
- Reversed relationship directions (`Movie→ACTED_IN→Person` → `Person→ACTED_IN→Movie`)
- Case-sensitive label mismatches (`:person` → `:Person`)
- Missing RETURN clauses

## Tests

```bash
python tests/test_system.py
# 7/7: reversed direction, invalid label, ambiguity, graph traversal,
#       follow-up, multi-step, vector search
```

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Connection refused | Check NEO4J_URI and credentials |
| No schema | Ensure Movies dataset is loaded |
| Low confidence | Rephrase question more specifically |
| API quota exceeded | Check Gemini API key / rate limits |

---
*Educational assignment for iCog Labs — Built with LangChain, Gemini, and Neo4j*
