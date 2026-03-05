"""
Main entry point for the NL-to-KG Query System.
Run this to interact with the system interactively.
"""
import sys
from src.pipeline import NLToKGQuerySystem


def main():
    """Main interactive loop."""
    try:
        # Initialize system
        system = NLToKGQuerySystem()
        
        print("\n" + "="*60)
        print("NL-to-KG QUERY SYSTEM - INTERACTIVE MODE")
        print("="*60)
        print("\nEnter your questions in natural language.")
        print("Commands:")
        print("  'exit' or 'quit' - Exit the system")
        print("  'summary' - Show conversation summary")
        print("  'clear' - Clear conversation history")
        print("\n" + "="*60 + "\n")
        
        while True:
            try:
                user_input = input("You: ").strip()
                
                if not user_input:
                    continue
                
                if user_input.lower() in ['exit', 'quit']:
                    print("\nGoodbye!")
                    break
                
                if user_input.lower() == 'summary':
                    system.show_conversation_summary()
                    continue
                
                if user_input.lower() == 'clear':
                    system.memory.clear()
                    print("Conversation history cleared.\n")
                    continue
                
                # Process the question
                result = system.process_question(user_input)
                
                print(f"\nSystem: {result.get('answer', 'No answer generated')}\n")
                
                if result.get("query"):
                    print(f"[Query Type: {result.get('type', 'unknown')}]")
                    print(f"[Confidence: {result.get('confidence', 'N/A')}]\n")
            
            except KeyboardInterrupt:
                print("\n\nInterrupted. Exiting...")
                break
            except Exception as e:
                print(f"\nError processing question: {e}\n")
                import traceback
                traceback.print_exc()
        
    except Exception as e:
        print(f"Fatal error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        try:
            if 'system' in locals():
                system.close()
        except:
            pass


if __name__ == "__main__":
    main()
