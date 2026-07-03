from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

class ChatRequest(BaseModel):
    message: str = Field(..., example="Show my attendance for this month.")
    student_id: Optional[str] = Field(None, example="STD101")

class ChatResponse(BaseModel):
    intent: str = Field(..., description="The identified user intent (e.g., Attendance, Marks, Fee Status, Homework, Timetable, General)")
    response: str = Field(..., description="The natural language answer to the user's query.")
    status: str = Field(..., description="A brief status summary (e.g., Good, Excellent, Pending, Paid, Completed, General)")
    planning: List[str] = Field(default_factory=list, description="The execution plan followed by the agent.")

class ChatHistoryItem(BaseModel):
    id: str
    session_id: str
    role: str  # "user" or "assistant"
    message: str
    intent: Optional[str] = None
    status: Optional[str] = None
    timestamp: str
