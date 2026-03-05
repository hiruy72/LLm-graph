"""
Demo script showcasing the NL-to-KG Query System.
Demonstrates all key features with realistic examples.
"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.pipeline import NLToKGQuerySystem


def demo_graph_traversal():
    """Demo 1: Graph traversal queries."""
    print("\n" + "="*70)
    print("DEMO 1: GRAPH TRAVERSAL - Explicit Relationship Questions")
    print("="*70)
    
    system = NLToKGQuerySystem()
    
    questions = [
        "Who acted in The Matrix?",
        "What movies did Tom Hanks appear in?",
        "Show me all directors and their movies"
    ]
    
    for q in questions:
        print(f"\n{'Question:':<12} {q}")
        result = system.process_question(q)
        print(f"{'Answer:':<12} {result.get('answer', 'No answer')}")
    
    system.close()


def demo_vector_search():
    """Demo 2: Vector search / semantic similarity."""
    print("\n" + "="*70)
    print("DEMO 2: VECTOR SEARCH - Semantic Similarity & Recommendations")
    print("="*70)
    
    system = NLToKGQuerySystem()
    
    questions = [
        "Find movies similar to Inception",
        "Recommend me sci-fi movies like The Matrix",
        "What are movies with similar themes to Memento?"
    ]
    
    for q in questions:
        print(f"\n{'Question:':<12} {q}")
        result = system.process_question(q)
        print(f"{'Answer:':<12} {result.get('answer', 'No answer')}")
    
    system.close()


def demo_conversation_memory():
    """Demo 3: Multi-turn conversation with memory."""
    print("\n" + "="*70)
    print("DEMO 3: CONVERSATION MEMORY - Follow-up Questions")
    print("="*70)
    
    system = NLToKGQuerySystem()
    system.verbose = False
    
    exchanges = [
        ("Who acted in Inception?", "Initial question"),
        ("How old were they when the movie was made?", "Follow-up using context"),
        ("Which of them won the most awards?", "Another follow-up")
    ]
    
    for question, context_desc in exchanges:
        print(f"\n{context_desc}:")
        print(f"{'Question:':<12} {question}")
        result = system.process_question(question)
        print(f"{'Answer:':<12} {result.get('answer', 'No answer')}")
    
    system.show_conversation_summary()
    system.close()


def demo_ambiguous_query():
    """Demo 4: Handling ambiguous queries."""
    print("\n" + "="*70)
    print("DEMO 4: AMBIGUITY DETECTION & CLARIFICATION")
    print("="*70)
    
    system = NLToKGQuerySystem()
    system.verbose = False
    
    ambiguous_questions = [
        "Show me connections between people",
        "Find something good",
        "Tell me about relationships"
    ]
    
    for q in ambiguous_questions:
        print(f"\n{'Question:':<12} {q}")
        result = system.process_question(q)
        
        if result.get('status') == 'ambiguous':
            print(f"{'Response:':<12} {result.get('answer', 'Clarification needed')}")
            print(f"{'Type:':<12} Ambiguity detected and clarification requested")
        else:
            print(f"{'Answer:':<12} {result.get('answer', 'No answer')}")
    
    system.close()


def demo_complex_multi_step():
    """Demo 5: Complex multi-step questions with agent."""
    print("\n" + "="*70)
    print("DEMO 5: COMPLEX MULTI-STEP QUESTIONS (Agent-based Decomposition)")
    print("="*70)
    
    system = NLToKGQuerySystem()
    system.verbose = False
    
    complex_questions = [
        "Compare the careers of top actors from The Matrix and Inception",
        "Which director has the most diverse cast across their movies?",
        "Find actors who have worked with multiple Oscar-winning directors"
    ]
    
    for q in complex_questions:
        print(f"\n{'Question:':<12} {q}")
        result = system.process_question(q)
        print(f"{'Answer:':<12} {result.get('answer', 'No answer')}")
        if result.get('type') == 'complex_multi_step':
            print(f"{'Iterations:':<12} {result.get('iterations', 0)} agent reasoning steps")
    
    system.close()


def demo_validation_and_retry():
    """Demo 6: Query validation and auto-correction."""
    print("\n" + "="*70)
    print("DEMO 6: VALIDATION & AUTO-CORRECTION")
    print("="*70)
    print("\nThis demo shows how the system validates and corrects problematic queries.")
    print("\nThe validator catches:")
    print("  - Reversed relationship directions")
    print("  - Non-existent node labels")
    print("  - Missing RETURN clauses")
    print("  - Incorrect property names\n")
    
    system = NLToKGQuerySystem()
    system.verbose = True  # Show detailed logs
    
    # Ask a question that might initially generate incorrect Cypher
    question = "Who directed The Shawshank Redemption?"
    print(f"\n{'Question:':<12} {question}")
    print("\nThe system will auto-validate and correct any problematic Cypher...\n")
    
    result = system.process_question(question)
    print(f"\n{'Final Answer:':<12} {result.get('answer', 'No answer')}")
    print(f"{'Confidence:':<12} {result.get('confidence', 'N/A')}")
    
    system.close()


def main():
    """Run all demos."""
    print("\n" + "="*70)
    print("NL-TO-KG QUERY SYSTEM - COMPREHENSIVE DEMO")
    print("="*70)
    print("\nThis demo showcases all key features of the system:")
    print("1. Graph Traversal (relationship queries)")
    print("2. Vector Search (semantic similarity)")
    print("3. Conversation Memory (multi-turn dialogue)")
    print("4. Ambiguity Detection (request clarification)")
    print("5. Complex Multi-Step Reasoning (agent decomposition)")
    print("6. Query Validation & Auto-Correction")
    
    try:
        demo_graph_traversal()
        demo_vector_search()
        demo_conversation_memory()
        demo_ambiguous_query()
        demo_complex_multi_step()
        demo_validation_and_retry()
        
        print("\n" + "="*70)
        print("DEMO COMPLETE")
        print("="*70)
        print("\nAll features demonstrated successfully!")
        
    except Exception as e:
        print(f"\nError during demo: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
