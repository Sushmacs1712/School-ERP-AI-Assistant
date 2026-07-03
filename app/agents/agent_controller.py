import json
import time
import re
import uuid
from datetime import datetime
from typing import List, Dict, Any, Tuple
import os

from google import genai
from google.genai import types

# Import Groq client conditionally
try:
    from groq import Groq
except ImportError:
    Groq = None

from app.utils.config import GEMINI_API_KEY, MODEL_NAME, GROQ_API_KEY, GROQ_MODEL_NAME
from app.tools.erp_tools import (
    query_attendance,
    query_marks,
    query_fees,
    query_homework,
    query_timetable,
)
from app.memory.database import get_chat_history, save_chat_message, save_execution_log

# Map of tool names to functions
TOOLS_MAP = {
    "query_attendance": query_attendance,
    "query_marks": query_marks,
    "query_fees": query_fees,
    "query_homework": query_homework,
    "query_timetable": query_timetable,
}

# List of tools for Gemini
GEMINI_TOOLS = [
    query_attendance,
    query_marks,
    query_fees,
    query_homework,
    query_timetable,
]

# List of tools for Groq
GROQ_TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "query_attendance",
            "description": "Retrieves the attendance records for a student.",
            "parameters": {
                "type": "object",
                "properties": {
                    "student_id": {"type": "string", "description": "The unique ID of the student (e.g. STD101)."}
                },
                "required": ["student_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "query_marks",
            "description": "Retrieves the subject-wise marks and grades for a student.",
            "parameters": {
                "type": "object",
                "properties": {
                    "student_id": {"type": "string", "description": "The unique ID of the student (e.g. STD101)."}
                },
                "required": ["student_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "query_fees",
            "description": "Retrieves the fee status, pending dues, and payment history for a student.",
            "parameters": {
                "type": "object",
                "properties": {
                    "student_id": {"type": "string", "description": "The unique ID of the student (e.g. STD101)."}
                },
                "required": ["student_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "query_homework",
            "description": "Retrieves the homework assignments and their completion status for a student.",
            "parameters": {
                "type": "object",
                "properties": {
                    "student_id": {"type": "string", "description": "The unique ID of the student (e.g. STD101)."}
                },
                "required": ["student_id"]
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "query_timetable",
            "description": "Retrieves the weekly timetable schedule for the student's class.",
            "parameters": {
                "type": "object",
                "properties": {
                    "student_id": {"type": "string", "description": "The unique ID of the student (e.g. STD101)."}
                },
                "required": ["student_id"]
            }
        }
    }
]

SYSTEM_INSTRUCTION = """
You are a helpful, production-ready AI School ERP Assistant.
You help students, teachers, and parents retrieve information regarding attendance, marks, fees, homework, and timetables.

The default student ID is STD101. If the user mentions a different student ID (e.g., STD102) or one is present in the chat history context, you must use that.

You have access to the following tools:
1. query_attendance(student_id): Get student attendance records.
2. query_marks(student_id): Get student marks.
3. query_fees(student_id): Get student fee structure and payment history.
4. query_homework(student_id): Get student pending homework and assignments.
5. query_timetable(student_id): Get student weekly timetable.

Instructions:
1. When asked a question, check if you need to fetch data. If so, call the appropriate tool(s) with the resolved student ID.
2. You can call multiple tools if the user requests multiple things (e.g., marks and attendance).
3. Once data is returned, analyze it and write a friendly, concise, natural language response.
4. Always respond strictly in JSON format matching this schema:
{
  "intent": "Identify primary intent (Attendance, Marks, Fee Status, Homework, Timetable, or General)",
  "response": "Your natural language response summarizing the findings.",
  "status": "A brief status summary (e.g. Good, Excellent, Pending, Paid, Completed, General)"
}
Do NOT include any other text outside the JSON. Do not wrap the JSON in markdown code blocks like ```json ... ```. Just return the JSON object directly.
"""

def generate_execution_plan(message: str, history: List[Dict[str, Any]]) -> List[str]:
    """
    Generates a step-by-step execution plan before executing the task.
    Fulfills Requirement 2 (AI Agent Planning).
    """
    # Try using Groq first (if API Key is present)
    if GROQ_API_KEY and Groq:
        try:
            client = Groq(api_key=GROQ_API_KEY)
            
            history_str = ""
            for item in history[-5:]:
                history_str += f"{item['role']}: {item['message']}\n"
                
            planner_prompt = f"""
            You are the planning module for a School ERP AI Agent.
            Given the User Query and Chat History, generate a step-by-step execution plan representing:
            User Query -> Identify Intent -> Select ERP Tool -> Fetch Data -> Generate Response.
            
            Current User Query: "{message}"
            Recent Chat History:
            {history_str}
            
            Return your response strictly as a JSON list of strings representing the execution steps. Do not include markdown code block styling.
            Example:
            ["Identify student ID as STD101", "Identify intent as Marks", "Call query_marks tool", "Analyze chemistry grade", "Generate response"]
            """
            
            response = client.chat.completions.create(
                model=GROQ_MODEL_NAME,
                messages=[{"role": "user", "content": planner_prompt}],
                response_format={"type": "json_object"}
            )
            plan = json.loads(response.choices[0].message.content.strip())
            if isinstance(plan, dict):
                for val in plan.values():
                    if isinstance(val, list):
                        return val
            if isinstance(plan, list):
                return plan
        except Exception as e:
            print(f"Error generating plan with Groq: {e}")

    # Try using Gemini (if API Key is present)
    elif GEMINI_API_KEY:
        try:
            client = genai.Client(api_key=GEMINI_API_KEY)
            
            history_str = ""
            for item in history[-5:]:
                history_str += f"{item['role']}: {item['message']}\n"
            
            planner_prompt = f"""
            You are the planning module for a School ERP AI Agent.
            Given the User Query and Chat History, generate a step-by-step execution plan representing:
            User Query -> Identify Intent -> Select ERP Tool -> Fetch Data -> Generate Response.
            
            Current User Query: "{message}"
            Recent Chat History:
            {history_str}
            
            Return your response strictly as a JSON list of strings representing the execution steps. Do not include markdown code block styling.
            Example:
            ["Identify student ID as STD101", "Identify intent as Marks", "Call query_marks tool", "Analyze chemistry grade", "Generate response"]
            """
            
            response = client.models.generate_content(
                model=MODEL_NAME,
                contents=planner_prompt,
                config=types.GenerateContentConfig(
                    response_mime_type="application/json"
                )
            )
            plan = json.loads(response.text.strip())
            if isinstance(plan, list):
                return plan
        except Exception as e:
            print(f"Error generating plan with Gemini: {e}")

    # Heuristic fallback plan if no API key or LLM fails
    return generate_execution_plan_fallback(message, history)


def generate_execution_plan_fallback(message: str, history: List[Dict[str, Any]]) -> List[str]:
    """Generates execution plan using heuristics when no API keys are present."""
    msg_lower = message.lower()
    intents = []
    if any(kw in msg_lower for kw in ["attendance", "present", "absent", "class"]):
        intents.append("Attendance")
    if any(kw in msg_lower for kw in ["mark", "score", "grade", "result", "report", "mathematics", "math", "science", "physics", "chemistry", "english", "history", "geography"]):
        intents.append("Marks")
    if any(kw in msg_lower for kw in ["fee", "fees", "paid", "due", "payment", "installment"]):
        intents.append("Fee Status")
    if any(kw in msg_lower for kw in ["homework", "assignment", "pending task"]):
        intents.append("Homework")
    if any(kw in msg_lower for kw in ["timetable", "schedule", "period", "routine"]):
        intents.append("Timetable")
        
    if not intents:
        for item in reversed(history[-3:]):
            prev_intent = item.get("intent")
            if prev_intent and prev_intent not in ["General", "None"] and prev_intent not in intents:
                intents.append(prev_intent)
                break
                
    if not intents:
        intents.append("General")
        
    student_id = "STD101"
    std_match = re.search(r"STD\d+", message, re.IGNORECASE)
    if std_match:
        student_id = std_match.group(0).upper()
    else:
        for item in reversed(history):
            if "STD" in item["message"].upper():
                hist_match = re.search(r"STD\d+", item["message"], re.IGNORECASE)
                if hist_match:
                    student_id = hist_match.group(0).upper()
                    break

    plan = [f"Identify student ID as {student_id}"]
    plan.append(f"Identify intent as {', '.join(intents)} (Fallback Logic)")
    for intent in intents:
        if intent == "Attendance":
            plan.append("Call query_attendance tool")
        elif intent == "Marks":
            plan.append("Call query_marks tool")
        elif intent == "Fee Status":
            plan.append("Call query_fees tool")
        elif intent == "Homework":
            plan.append("Call query_homework tool")
        elif intent == "Timetable":
            plan.append("Call query_timetable tool")
            
    plan.append(f"Formulate response for {', '.join(intents)}")
    return plan


def parse_agent_response(text: str) -> Tuple[str, str, str]:
    """Parses the JSON response from the agent, returning (intent, response, status)."""
    text = text.strip()
    
    json_match = re.search(r"\{.*\}", text, re.DOTALL)
    if json_match:
        text = json_match.group(0)
    
    try:
        data = json.loads(text)
        return (
            data.get("intent", "General"),
            data.get("response", "Could not process request."),
            data.get("status", "General")
        )
    except Exception:
        return ("General", text, "General")


def execute_agent_chat_fallback(message: str, history: List[Dict[str, Any]], plan: List[str]) -> Tuple[str, str, str]:
    """Runs a keyword-based rule agent loop that queries the database directly and returns results."""
    msg_lower = message.lower()
    
    # Resolve student ID
    student_id = "STD101"
    std_match = re.search(r"STD\d+", message, re.IGNORECASE)
    if std_match:
        student_id = std_match.group(0).upper()
    else:
        for item in reversed(history):
            if "STD" in item["message"].upper():
                hist_match = re.search(r"STD\d+", item["message"], re.IGNORECASE)
                if hist_match:
                    student_id = hist_match.group(0).upper()
                    break
                    
    intents = []
    if any(kw in msg_lower for kw in ["attendance", "present", "absent", "class"]):
        intents.append("Attendance")
    if any(kw in msg_lower for kw in ["mark", "score", "grade", "result", "report", "mathematics", "math", "science", "physics", "chemistry", "english", "history", "geography"]):
        intents.append("Marks")
    if any(kw in msg_lower for kw in ["fee", "fees", "paid", "due", "payment", "installment"]):
        intents.append("Fee Status")
    if any(kw in msg_lower for kw in ["homework", "assignment", "pending task"]):
        intents.append("Homework")
    if any(kw in msg_lower for kw in ["timetable", "schedule", "period", "routine"]):
        intents.append("Timetable")
        
    if not intents:
        for item in reversed(history[-3:]):
            prev_intent = item.get("intent")
            if prev_intent and prev_intent not in ["General", "None"] and prev_intent not in intents:
                intents.append(prev_intent)
                break
                
    if not intents:
        intents.append("General")
        
    responses = []
    statuses = []
    
    for intent in intents:
        if intent == "Attendance":
            data = query_attendance(student_id)
            if "error" not in data:
                responses.append(f"Student {student_id} ({data['name']}) has an attendance rate of {data['attendance_percentage']}%. They have attended {data['present_classes']} out of {data['total_classes']} classes, with {data['absent_classes']} absences.")
                statuses.append("Good" if data['attendance_percentage'] >= 75 else "Below Average")
            else:
                responses.append(f"Could not retrieve attendance records: {data['error']}")
                statuses.append("Error")
                
        elif intent == "Marks":
            data = query_marks(student_id)
            if "error" not in data:
                marks = data.get("marks", {})
                if "highest" in msg_lower or "best" in msg_lower:
                    highest_sub = max(marks.keys(), key=lambda k: marks[k]["score"])
                    highest_score = marks[highest_sub]["score"]
                    highest_grade = marks[highest_sub]["grade"]
                    responses.append(f"The subject with the highest score is {highest_sub} with a score of {highest_score} (Grade: {highest_grade}).")
                    statuses.append("Excellent")
                elif "mathematics" in msg_lower or "math" in msg_lower:
                    math_info = marks.get("Mathematics", {})
                    responses.append(f"Your Mathematics score is {math_info.get('score')} with grade {math_info.get('grade')}.")
                    statuses.append("Good")
                else:
                    subjects_str = ", ".join([f"{sub}: {info['score']} ({info['grade']})" for sub, info in marks.items()])
                    responses.append(f"Student {student_id} ({data['name']})'s marks for {data['semester']} are: {subjects_str}.")
                    statuses.append("Excellent")
            else:
                responses.append(f"Could not retrieve marks records: {data['error']}")
                statuses.append("Error")
                
        elif intent == "Fee Status":
            data = query_fees(student_id)
            if "error" not in data:
                if "paid" in msg_lower:
                    if data["pending_fee"] == 0:
                        responses.append(f"Yes, you have fully paid your fees.")
                    else:
                        responses.append(f"No, your fees are {data['status']}. You have a pending amount of ${data['pending_fee']}.")
                else:
                    responses.append(f"Student {student_id} ({data['name']}) has a total fee of ${data['total_fee']}. Amount paid: ${data['paid_fee']}. Pending amount: ${data['pending_fee']}. Fee status: {data['status']}.")
                statuses.append(data["status"])
            else:
                responses.append(f"Could not retrieve fees details: {data['error']}")
                statuses.append("Error")
                
        elif intent == "Homework":
            data = query_homework(student_id)
            if "error" not in data:
                assignments = data.get("assignments", [])
                pending = [a for a in assignments if a["status"] == "Pending"]
                responses.append(f"Student {student_id} has {len(assignments)} assignments in total. {len(pending)} are pending.")
                statuses.append("Pending" if pending else "Completed")
            else:
                responses.append(f"Could not retrieve homework info: {data['error']}")
                statuses.append("Error")
                
        elif intent == "Timetable":
            data = query_timetable(student_id)
            if "error" not in data:
                responses.append(f"Timetable for student {student_id} ({data['class']}) has been successfully fetched.")
                statuses.append("General")
            else:
                responses.append(f"Could not retrieve timetable: {data['error']}")
                statuses.append("Error")
                
        elif intent == "General":
            responses.append("I am a School ERP Assistant. How can I assist you today?")
            statuses.append("General")
            
    final_response = " ".join(responses)
    final_intent = ", ".join(intents)
    final_status = ", ".join(statuses)
    
    return final_intent, final_response, final_status


def execute_agent_chat(message: str, session_id: str) -> Dict[str, Any]:
    """
    Executes the agent chat loop with tool calling and conversation memory.
    Fulfills Requirements 2, 3, 4, 5, 7.
    """
    start_time = time.time()
    
    # 1. Fetch History
    history = get_chat_history(session_id)
    
    # 2. Generate Plan
    plan = generate_execution_plan(message, history)
    
    # 3. Check which API key is configured to execute chat loop
    intent, final_response_text, status = "General", "Could not process request.", "General"
    selected_tools_called = []
    
    # GROQ PATHWAY
    if GROQ_API_KEY and Groq:
        try:
            client = Groq(api_key=GROQ_API_KEY)
            
            messages = [
                {"role": "system", "content": SYSTEM_INSTRUCTION}
            ]
            for item in history:
                role = "user" if item["role"] == "user" else "assistant"
                messages.append({"role": role, "content": item["message"]})
            messages.append({"role": "user", "content": message})
            
            # First Groq LLM Turn (no json response_format — incompatible with tool calling)
            response = client.chat.completions.create(
                model=GROQ_MODEL_NAME,
                messages=messages,
                tools=GROQ_TOOLS,
                tool_choice="auto",
            )
            
            response_message = response.choices[0].message
            
            if response_message.tool_calls:
                messages.append(response_message)
                for tool_call in response_message.tool_calls:
                    tool_name = tool_call.function.name
                    tool_args = json.loads(tool_call.function.arguments)
                    selected_tools_called.append(tool_name)
                    
                    if tool_name in TOOLS_MAP:
                        try:
                            tool_result = TOOLS_MAP[tool_name](**tool_args)
                        except Exception as e:
                            tool_result = {"error": f"Tool execution failed: {str(e)}", "status": "failed"}
                    else:
                        tool_result = {"error": f"Tool {tool_name} not found.", "status": "failed"}
                        
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tool_call.id,
                        "name": tool_name,
                        "content": json.dumps(tool_result)
                    })
                    
                # Second Groq LLM Turn to summarize tool results
                final_response = client.chat.completions.create(
                    model=GROQ_MODEL_NAME,
                    messages=messages,
                    response_format={"type": "json_object"}
                )
                final_text = final_response.choices[0].message.content
            else:
                final_text = response_message.content
                
            intent, final_response_text, status = parse_agent_response(final_text)
            
        except Exception as e:
            print(f"Error during Groq execution: {e}. Falling back to Rule-Based logic.")
            intent, final_response_text, status = execute_agent_chat_fallback(message, history, plan)
            selected_tools_called = [p.replace("Call ", "").replace(" tool", "") for p in plan if "Call " in p]
            
    # GEMINI PATHWAY
    elif GEMINI_API_KEY:
        try:
            client = genai.Client(api_key=GEMINI_API_KEY)
            
            contents = []
            for item in history:
                role = "user" if item["role"] == "user" else "model"
                contents.append(
                    types.Content(
                        role=role,
                        parts=[types.Part.from_text(text=item["message"])]
                    )
                )
            contents.append(
                types.Content(
                    role="user",
                    parts=[types.Part.from_text(text=message)]
                )
            )
            
            for _ in range(5):
                response = client.models.generate_content(
                    model=MODEL_NAME,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_INSTRUCTION,
                        tools=GEMINI_TOOLS,
                    )
                )
                contents.append(response.candidates[0].content)
                
                function_calls = response.function_calls
                if not function_calls:
                    break
                    
                tool_parts = []
                for call in function_calls:
                    tool_name = call.name
                    tool_args = call.args
                    selected_tools_called.append(tool_name)
                    
                    if tool_name in TOOLS_MAP:
                        try:
                            tool_result = TOOLS_MAP[tool_name](**tool_args)
                        except Exception as e:
                            tool_result = {"error": f"Tool execution failed: {str(e)}", "status": "failed"}
                    else:
                        tool_result = {"error": f"Tool {tool_name} not found.", "status": "failed"}
                        
                    tool_parts.append(
                        types.Part.from_function_response(
                            name=tool_name,
                            response=tool_result
                        )
                    )
                contents.append(
                    types.Content(
                        role="tool",
                        parts=tool_parts
                    )
                )
                
            final_text = contents[-1].parts[0].text if contents[-1].parts else "{}"
            intent, final_response_text, status = parse_agent_response(final_text)
            
        except Exception as e:
            print(f"Error during Gemini execution: {e}. Falling back to Rule-Based logic.")
            intent, final_response_text, status = execute_agent_chat_fallback(message, history, plan)
            selected_tools_called = [p.replace("Call ", "").replace(" tool", "") for p in plan if "Call " in p]
            
    # RULE-BASED FALLBACK PATHWAY
    else:
        intent, final_response_text, status = execute_agent_chat_fallback(message, history, plan)
        selected_tools_called = [p.replace("Call ", "").replace(" tool", "") for p in plan if "Call " in p]
        
    # 4. Save to Database & Log Execution
    user_msg_id = str(uuid.uuid4())
    assistant_msg_id = str(uuid.uuid4())
    
    save_chat_message(user_msg_id, session_id, "user", message)
    save_chat_message(assistant_msg_id, session_id, "assistant", final_response_text, intent, status)
    
    execution_time_ms = (time.time() - start_time) * 1000
    selected_tool = ", ".join(selected_tools_called) if selected_tools_called else "None"
    save_execution_log(
        user_query=message,
        identified_intent=intent,
        selected_tool=selected_tool,
        execution_time_ms=execution_time_ms,
        response=final_response_text
    )
    
    return {
        "intent": intent,
        "response": final_response_text,
        "status": status,
        "planning": plan
    }
