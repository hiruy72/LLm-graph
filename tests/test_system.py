"""
Comprehensive test suite for the NL-to-KG Query System.
Demonstrates all required functionality and edge cases.
"""
import sys
import os

# Add project to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.pipeline import NLToKGQuerySystem
from src.neo4j_connector import Neo4jConnector
from src.cypher_generator import CypherGenerator, CypherValidator
from config.settings import CONFIDENCE_THRESHOLD
import json


class TestSuite:
    """Complete test suite for NL-to-KG system."""

    def __init__(self):
        """Initialize test suite."""
        self.system = None
        self.results = []

    def setup(self):
        """Setup the system for testing."""
        print("[TEST SETUP] Initializing system...")
        try:
            self.system = NLToKGQuerySystem()
            self.system.verbose = False
            print("[TEST SETUP] System initialized successfully \n")
            return True
        except Exception as e:
            import traceback
            traceback.print_exc()
            print(f"[TEST SETUP FAILED] {e} \n")
            return False

    def test_validation_reversed_relationship(self):
        """
        TEST 1: Validation catches reversed relationship direction
        """
        print("\n" + "="*70)
        print("TEST 1: Validation Catches Reversed Relationship Direction")
        print("="*70)
        
        question = "Who directed The Matrix?"
        
        bad_query = """
        MATCH (m:Movie {title: 'The Matrix'})-[:DIRECTED]->(p:Person)
        RETURN p.name
        """
        print(f"Question: {question}")
        confidence, details = self.system.cypher_validator.validate_query(bad_query, question)
        
        print(f"Validation Score: {confidence:.2f}")
        test_passed = confidence < CONFIDENCE_THRESHOLD
        
        self.results.append({"test": "Validation - Reversed Direction", "passed": test_passed})
        print(f"\n[PASS] TEST PASSED" if test_passed else "[FAIL] TEST FAILED")
        return test_passed

    def test_validation_invalid_label(self):
        """
        TEST 2: Validation catches invalid node labels
        """
        print("\n" + "="*70)
        print("TEST 2: Validation Catches Invalid Node Labels")
        print("="*70)
        
        question = "Show me all actors"
        bad_query = """
        MATCH (a:actor)
        RETURN a.name
        """
        print(f"Question: {question}")
        confidence, details = self.system.cypher_validator.validate_query(bad_query, question)
        
        print(f"Validation Score: {confidence:.2f}")
        test_passed = confidence < CONFIDENCE_THRESHOLD
        
        self.results.append({"test": "Validation - Invalid Label", "passed": test_passed})
        print(f"\n[PASS] TEST PASSED" if test_passed else "[FAIL] TEST FAILED")
        return test_passed

    def test_validation_ambiguous_query(self):
        """
        TEST 3: System detects ambiguous queries
        """
        print("\n" + "="*70)
        print("TEST 3: System Detects Ambiguous Queries")
        print("="*70)
        
        ambiguous_question = "Show me connections between people"
        print(f"Question: {ambiguous_question}")
        
        ambiguity_check = self.system.ambiguity_detector.detect_ambiguity(ambiguous_question)
        print(f"Ambiguity Detected: {ambiguity_check['is_ambiguous']}")
        
        test_passed = ambiguity_check['is_ambiguous']
        self.results.append({"test": "Ambiguity Detection", "passed": test_passed})
        print(f"\n[PASS] TEST PASSED" if test_passed else "[FAIL] TEST FAILED")
        return test_passed

    def test_graph_traversal_question(self):
        """
        TEST 4: Graph traversal for explicit relationships
        """
        print("\n" + "="*70)
        print("TEST 4: Graph Traversal - Explicit Relationship")
        print("="*70)
        
        question = "Who acted in The Matrix?"
        print(f"Question: {question}\n")
        
        result = self.system.process_question(question)
        print(f"Answer: {result.get('answer', 'No answer')}")
        
        test_passed = result.get('status') == 'success'
        self.results.append({"test": "Graph Traversal Query", "passed": test_passed})
        print(f"\n[PASS] TEST PASSED" if test_passed else "[FAIL] TEST FAILED")
        return test_passed

    def print_summary(self):
        """Print test summary."""
        print("\n\n" + "="*70)
        print("TEST SUMMARY")
        print("="*70)
        
        total = len(self.results)
        passed = sum(1 for r in self.results if r.get('passed', False))
        print(f"\nTests Passed: {passed}/{total}")
        
        for i, result in enumerate(self.results, 1):
            status = "[PASS]" if result.get('passed', False) else "[FAIL]"
            print(f"{i}. {result['test']}: {status}")

    def run_all_tests(self):
        """Run all tests."""
        if not self.setup():
            return False
        
        self.test_validation_reversed_relationship()
        self.test_validation_invalid_label()
        self.test_validation_ambiguous_query()
        self.test_graph_traversal_question()
        
        self.print_summary()
        
        if self.system:
            self.system.close()
        
        return True


if __name__ == "__main__":
    suite = TestSuite()
    suite.run_all_tests()
