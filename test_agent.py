import sys
import os
import json

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

from app.agents.agent_controller import execute_agent_chat
from app.memory.database import get_chat_history, get_all_execution_logs

def run_test(query: str, session_id: str = "test_session_1"):
    print(f"\n==================================================")
    print(f"QUERY: '{query}'")
    print(f"==================================================")
    try:
        result = execute_agent_chat(query, session_id)
        print("AGENT RESULT:")
        print(json.dumps(result, indent=2))
        return result
    except Exception as e:
        print(f"CRITICAL ERROR EXECUTING AGENT: {str(e)}")
        import traceback
        traceback.print_exc()
        return None

def main():
    print("Starting Phase 3 AI Agent Foundation Verification Tests...")
    
    # Check environment
    gemini_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    print(f"GEMINI_API_KEY present: {bool(gemini_key)}")
    
    # 1. Single intent queries
    run_test("Show my attendance.")
    run_test("Show my Mathematics marks.")
    run_test("Have I paid my fees?")
    
    # 2. Multiple intents query
    run_test("Show my attendance and pending fees.")
    
    # 3. Conversational / Multi-turn query
    run_test("Show my marks.", session_id="test_session_2")
    run_test("Which subject has the highest score?", session_id="test_session_2")
    
    print("\n--- Checking Database Logs ---")
    logs = get_all_execution_logs()
    print(f"Total execution logs written: {len(logs)}")
    if logs:
        print("Last log entry:")
        print(json.dumps(logs[0], indent=2))

if __name__ == "__main__":
    main()
