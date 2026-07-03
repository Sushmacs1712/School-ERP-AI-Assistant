import sqlite3
import os
import json
from datetime import datetime
from typing import List, Dict, Any

# Resolve database path in project root
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
DB_PATH = os.path.join(PROJECT_ROOT, "chat_history.db")

def init_db():
    """Initializes the SQLite database and creates tables if they don't exist."""
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # Chat History Table
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chat_history (
            id TEXT PRIMARY KEY,
            session_id TEXT NOT NULL,
            role TEXT NOT NULL,
            message TEXT NOT NULL,
            intent TEXT,
            status TEXT,
            timestamp TEXT NOT NULL
        )
    """)
    
    # ERP Execution Logs Table (Required for requirement 7)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS execution_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_query TEXT NOT NULL,
            identified_intent TEXT NOT NULL,
            selected_tool TEXT,
            execution_time_ms REAL NOT NULL,
            response TEXT NOT NULL,
            timestamp TEXT NOT NULL
        )
    """)
    
    conn.commit()
    conn.close()

def save_chat_message(msg_id: str, session_id: str, role: str, message: str, intent: str = None, status: str = None) -> Dict[str, Any]:
    """Saves a message to the chat history database."""
    timestamp = datetime.now().isoformat()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO chat_history (id, session_id, role, message, intent, status, timestamp)
        VALUES (?, ?, ?, ?, ?, ?, ?)
    """, (msg_id, session_id, role, message, intent, status, timestamp))
    conn.commit()
    conn.close()
    
    return {
        "id": msg_id,
        "session_id": session_id,
        "role": role,
        "message": message,
        "intent": intent,
        "status": status,
        "timestamp": timestamp
    }

def get_chat_history(session_id: str) -> List[Dict[str, Any]]:
    """Retrieves chat history for a specific session sorted by timestamp."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, session_id, role, message, intent, status, timestamp 
        FROM chat_history 
        WHERE session_id = ? 
        ORDER BY timestamp ASC
    """, (session_id,))
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]

def get_all_chat_history() -> List[Dict[str, Any]]:
    """Retrieves all chat history items sorted by timestamp."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, session_id, role, message, intent, status, timestamp 
        FROM chat_history 
        ORDER BY timestamp ASC
    """)
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]

def save_execution_log(user_query: str, identified_intent: str, selected_tool: str, execution_time_ms: float, response: str) -> Dict[str, Any]:
    """Saves an ERP execution log as required."""
    timestamp = datetime.now().isoformat()
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO execution_logs (user_query, identified_intent, selected_tool, execution_time_ms, response, timestamp)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (user_query, identified_intent, selected_tool, execution_time_ms, response, timestamp))
    conn.commit()
    conn.close()
    
    return {
        "user_query": user_query,
        "identified_intent": identified_intent,
        "selected_tool": selected_tool,
        "execution_time_ms": execution_time_ms,
        "response": response,
        "timestamp": timestamp
    }

def get_all_execution_logs() -> List[Dict[str, Any]]:
    """Retrieves all execution logs."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    cursor.execute("""
        SELECT id, user_query, identified_intent, selected_tool, execution_time_ms, response, timestamp 
        FROM execution_logs 
        ORDER BY timestamp DESC
    """)
    rows = cursor.fetchall()
    conn.close()
    
    return [dict(row) for row in rows]

# Initialize tables immediately on import
init_db()
