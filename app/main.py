import uuid
from datetime import datetime
from typing import List, Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
import logging

from app.agents.agent_controller import execute_agent_chat
from app.memory.database import get_all_execution_logs, get_chat_history
from app.models.schemas import ChatHistoryItem, ChatResponse

app = FastAPI(
    title="School ERP AI Assistant API",
    description="An AI-powered School ERP Assistant to manage student queries about attendance, marks, fees, homework, and timetable.",
    version="1.0.0",
)


class ChatRequest(BaseModel):
    message: str = Field(..., example="Show my attendance for this month.")
    session_id: Optional[str] = Field(None, example="550e8400-e29b-41d4-a716-446655440000")


class ChatApiResponse(ChatResponse):
    session_id: str
    timestamp: str


class ExecutionLogItem(BaseModel):
    id: int
    user_query: str
    identified_intent: str
    selected_tool: Optional[str] = None
    execution_time_ms: float
    response: str
    timestamp: str


@app.get("/")
def read_root():
    return {
        "status": "online",
        "message": "Welcome to the School ERP AI Assistant API. The server is running successfully.",
    }


logger = logging.getLogger(__name__)


@app.post("/api/chat", response_model=ChatApiResponse)
def chat(request: ChatRequest):
    session_id = request.session_id or str(uuid.uuid4())
    try:
        result = execute_agent_chat(request.message, session_id)
    except Exception as e:
        logger.exception("Unexpected error in /api/chat")
        raise HTTPException(status_code=500, detail=f"An unexpected error occurred: {str(e)}")
    return ChatApiResponse(
        session_id=session_id,
        intent=result["intent"],
        planning=result["planning"],
        response=result["response"],
        status=result["status"],
        timestamp=datetime.now().isoformat(),
    )


@app.get("/api/history/{session_id}", response_model=List[ChatHistoryItem])
def get_history(session_id: str):
    return get_chat_history(session_id)


@app.get("/api/logs", response_model=List[ExecutionLogItem])
def get_logs():
    return get_all_execution_logs()
