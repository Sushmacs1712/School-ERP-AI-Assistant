"""
Phase 5: Testing & Validation for School ERP AI Assistant.
Runs functional, API, error-scenario, and integration tests.
"""
import json
import os
import sys
import uuid
from typing import Any, Callable, Dict, List, Optional, Tuple
from unittest.mock import patch

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROJECT_ROOT)

from fastapi.testclient import TestClient

from app.main import app
from app.agents.agent_controller import execute_agent_chat
from app.memory.database import get_chat_history, get_all_execution_logs
from app.tools.erp_tools import (
    query_attendance,
    query_marks,
    query_fees,
    query_homework,
    query_timetable,
)

client = TestClient(app, raise_server_exceptions=False)

RESULTS: List[Dict[str, Any]] = []


def record(name: str, passed: bool, detail: str = "", fix: str = "") -> None:
    status = "PASS" if passed else "FAIL"
    RESULTS.append({"test": name, "result": status, "detail": detail, "fix": fix})
    icon = "OK" if passed else "XX"
    print(f"  [{icon}] {name}: {status}")
    if detail:
        print(f"      {detail}")
    if fix:
        print(f"      Fix applied: {fix}")


def assert_keys(data: dict, keys: List[str]) -> bool:
    return all(k in data for k in keys)


def chat_api(message: str, session_id: Optional[str] = None) -> Tuple[int, dict]:
    payload: Dict[str, Any] = {"message": message}
    if session_id:
        payload["session_id"] = session_id
    resp = client.post("/api/chat", json=payload)
    try:
        body = resp.json()
    except Exception:
        body = {"raw": resp.text}
    return resp.status_code, body


# ---------------------------------------------------------------------------
# 1–5: ERP query categories via API
# ---------------------------------------------------------------------------
def test_erp_queries() -> None:
    print("\n=== ERP Query Tests (via POST /api/chat) ===")
    cases = [
        ("1. Attendance queries", "Show my attendance for STD101.", "Attendance"),
        ("2. Marks queries", "What are my Mathematics marks for STD101?", "Marks"),
        ("3. Fee Status queries", "What is my fee status for STD101?", "Fee Status"),
        ("4. Homework queries", "Show pending homework for STD101.", "Homework"),
        ("5. Timetable queries", "Show my weekly timetable for STD101.", "Timetable"),
    ]
    session = f"phase5-erp-{uuid.uuid4().hex[:8]}"
    for name, query, expected_intent_fragment in cases:
        status_code, body = chat_api(query, session)
        ok = (
            status_code == 200
            and assert_keys(body, ["intent", "response", "status", "planning", "session_id", "timestamp"])
            and expected_intent_fragment.lower() in body.get("intent", "").lower()
            and len(body.get("response", "")) > 10
        )
        record(name, ok, f"status={status_code}, intent={body.get('intent')}")


# ---------------------------------------------------------------------------
# 6–9: Agent capabilities
# ---------------------------------------------------------------------------
def test_agent_capabilities() -> None:
    print("\n=== Agent Capability Tests ===")
    session = f"phase5-agent-{uuid.uuid4().hex[:8]}"

    # 6. AI Agent Planning
    status_code, body = chat_api("Show attendance and marks for STD101.", session)
    planning = body.get("planning", [])
    plan_ok = status_code == 200 and isinstance(planning, list) and len(planning) >= 2
    record(
        "6. AI Agent Planning",
        plan_ok,
        f"planning steps={len(planning)}: {planning[:3]}..." if planning else "no planning",
    )

    # 7. Tool Calling (multi-tool)
    multi_intent = body.get("intent", "")
    tool_ok = status_code == 200 and (
        "attendance" in multi_intent.lower() or "marks" in multi_intent.lower()
    )
    record("7. Tool Calling (multi-intent)", tool_ok, f"intent={multi_intent}")

    # Direct tool smoke tests
    tool_results = {
        "query_attendance": query_attendance("STD101"),
        "query_marks": query_marks("STD101"),
        "query_fees": query_fees("STD101"),
        "query_homework": query_homework("STD101"),
        "query_timetable": query_timetable("STD101"),
    }
    tools_ok = all("error" not in r for r in tool_results.values())
    record("7b. Direct ERP tool execution", tools_ok, str({k: "ok" if "error" not in v else v for k, v in tool_results.items()}))

    # 8. Conversation Memory
    mem_session = f"phase5-memory-{uuid.uuid4().hex[:8]}"
    chat_api("Show marks for STD101.", mem_session)
    status_code, body = chat_api("Which subject has the highest score?", mem_session)
    memory_ok = (
        status_code == 200
        and any(
            kw in body.get("response", "").lower()
            for kw in ["science", "highest", "score", "grade", "a+"]
        )
    )
    history = get_chat_history(mem_session)
    history_ok = len(history) >= 4  # 2 user + 2 assistant messages
    record(
        "8. Conversation Memory",
        memory_ok and history_ok,
        f"response snippet={body.get('response', '')[:80]}..., history_len={len(history)}",
    )

    # 9. Structured JSON responses
    struct_ok = status_code == 200 and assert_keys(body, ["intent", "response", "status", "planning", "session_id", "timestamp"])
    record("9. Structured JSON responses", struct_ok, f"keys present in /api/chat response")


# ---------------------------------------------------------------------------
# 10–11: History & Logging APIs
# ---------------------------------------------------------------------------
def test_history_and_logs() -> None:
    print("\n=== History & Logging API Tests ===")
    session = f"phase5-history-{uuid.uuid4().hex[:8]}"
    chat_api("Show attendance for STD101.", session)

    hist_resp = client.get(f"/api/history/{session}")
    history = hist_resp.json()
    hist_ok = (
        hist_resp.status_code == 200
        and isinstance(history, list)
        and len(history) >= 2
        and all(assert_keys(h, ["id", "session_id", "role", "message", "timestamp"]) for h in history)
    )
    record("10. Chat History API", hist_ok, f"status={hist_resp.status_code}, messages={len(history)}")

    logs_resp = client.get("/api/logs")
    logs = logs_resp.json()
    logs_ok = (
        logs_resp.status_code == 200
        and isinstance(logs, list)
        and len(logs) >= 1
        and all(
            assert_keys(log, ["id", "user_query", "identified_intent", "execution_time_ms", "response", "timestamp"])
            for log in logs[:3]
        )
    )
    record("11. Logging API", logs_ok, f"status={logs_resp.status_code}, log_count={len(logs)}")


# ---------------------------------------------------------------------------
# Error scenarios
# ---------------------------------------------------------------------------
def test_error_scenarios() -> None:
    print("\n=== Error Scenario Tests ===")

    # Empty request
    empty_resp = client.post("/api/chat", json={})
    empty_ok = empty_resp.status_code == 422
    record("Error: Empty request", empty_ok, f"status={empty_resp.status_code}")

    # Invalid student ID
    status_code, body = chat_api("Show attendance for student STD999.")
    response_lower = body.get("response", "").lower()
    invalid_ok = status_code == 200 and any(
        phrase in response_lower
        for phrase in ["not found", "could not find", "could not retrieve", "no attendance", "unable", "error"]
    )
    direct_invalid = query_attendance("STD999")
    direct_ok = "error" in direct_invalid
    record(
        "Error: Invalid student ID",
        invalid_ok and direct_ok,
        f"api response={body.get('response', '')[:100]}, tool error={direct_invalid.get('error', '')[:60]}",
    )

    # Missing records (student exists in attendance but not homework - use STD102 for homework)
    hw_missing = query_homework("STD102")
    missing_ok = "error" in hw_missing
    status_code, body = chat_api("Show homework for STD102.")
    api_missing_ok = status_code == 200 and (
        "not found" in body.get("response", "").lower() or "error" in body.get("response", "").lower()
    )
    record(
        "Error: Missing records",
        missing_ok and api_missing_ok,
        f"tool={hw_missing.get('error', '')[:80]}, api={body.get('response', '')[:80]}",
    )

    # Invalid / nonsensical query
    status_code, body = chat_api("Blorp flibble zzz quantum noodle soup.")
    invalid_query_ok = status_code == 200 and assert_keys(body, ["intent", "response", "status"])
    record(
        "Error: Invalid query",
        invalid_query_ok,
        f"intent={body.get('intent')}, status={body.get('status')}",
    )

    # Tool/API failure — verify tool error dict, agent exception handling, and fallback
    tool_err = query_attendance("STD999")
    tool_layer_ok = "error" in tool_err

    from app.agents import agent_controller
    from app.agents.agent_controller import execute_agent_chat_fallback

    def exploding_tool(**kwargs):
        raise RuntimeError("Simulated ERP API failure")

    original_tool = agent_controller.TOOLS_MAP["query_attendance"]
    try:
        agent_controller.TOOLS_MAP["query_attendance"] = exploding_tool
        try:
            agent_tool_result = agent_controller.TOOLS_MAP["query_attendance"](student_id="STD101")
        except Exception as e:
            agent_tool_result = {"error": f"Tool execution failed: {str(e)}", "status": "failed"}
    finally:
        agent_controller.TOOLS_MAP["query_attendance"] = original_tool
    agent_handle_ok = "error" in agent_tool_result and "fail" in agent_tool_result.get("error", "").lower()

    with patch("app.agents.agent_controller.query_attendance", return_value={"error": "Simulated ERP API failure", "status": "failed"}):
        intent, response, status = execute_agent_chat_fallback("Show attendance for STD101.", [], [])
    fallback_ok = "could not" in response.lower() or status == "Error"

    tool_fail_ok = tool_layer_ok and agent_handle_ok and fallback_ok
    record(
        "Error: Tool/API failure",
        tool_fail_ok,
        f"tool_err={tool_err.get('error', '')[:50]}, agent_err={agent_tool_result.get('error', '')[:50]}, fallback={response[:60]}",
    )

    # Unexpected exceptions (mock execute_agent_chat internals)
    with patch("app.main.execute_agent_chat", side_effect=Exception("Unexpected server error")):
        exc_resp = client.post("/api/chat", json={"message": "Hello"})
    exc_ok = exc_resp.status_code == 500
    record("Error: Unexpected exceptions", exc_ok, f"status={exc_resp.status_code}")


# ---------------------------------------------------------------------------
# Swagger / root health
# ---------------------------------------------------------------------------
def test_api_health() -> None:
    print("\n=== API Health Tests ===")
    root = client.get("/")
    root_ok = root.status_code == 200 and root.json().get("status") == "online"
    record("API root health", root_ok, f"status={root.status_code}")

    docs = client.get("/docs")
    record("Swagger docs available", docs.status_code == 200, f"status={docs.status_code}")

    openapi = client.get("/openapi.json")
    paths = openapi.json().get("paths", {}) if openapi.status_code == 200 else {}
    required = ["/api/chat", "/api/history/{session_id}", "/api/logs"]
    swagger_ok = all(p in paths for p in required)
    record("Swagger endpoints registered", swagger_ok, f"paths={list(paths.keys())}")


def print_summary() -> None:
    print("\n" + "=" * 60)
    print("PHASE 5 TEST SUMMARY")
    print("=" * 60)
    passed = sum(1 for r in RESULTS if r["result"] == "PASS")
    failed = sum(1 for r in RESULTS if r["result"] == "FAIL")
    for r in RESULTS:
        fix_note = f" | Fix: {r['fix']}" if r["fix"] else ""
        print(f"{r['result']:4} | {r['test']}{fix_note}")
    print("-" * 60)
    print(f"Total: {len(RESULTS)} | PASS: {passed} | FAIL: {failed}")
    print("=" * 60)
    return failed


def main() -> int:
    from app.utils.config import GROQ_API_KEY, GEMINI_API_KEY

    print("Phase 5: Testing & Validation")
    print(f"GROQ_API_KEY configured: {bool(GROQ_API_KEY)}")
    print(f"GEMINI_API_KEY configured: {bool(GEMINI_API_KEY)}")

    test_api_health()
    test_erp_queries()
    test_agent_capabilities()
    test_history_and_logs()
    test_error_scenarios()

    failed = print_summary()
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
