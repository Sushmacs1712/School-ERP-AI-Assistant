# School ERP AI Assistant

## Project Overview

The School ERP AI Assistant is an AI-powered assistant built using FastAPI and Groq LLM. It allows students, teachers, and parents to interact with a School ERP system using natural language. The assistant understands user intent, selects the appropriate ERP service, retrieves information from mock ERP data, maintains conversation context, and generates structured responses.

---

## Features

- AI-powered natural language query handling
- Intent detection and agent planning
- Attendance management
- Marks retrieval
- Fee status checking
- Homework tracking
- Timetable access
- Conversation memory
- Multi-step tool execution
- Academic performance summary
- Natural language search
- Structured JSON responses
- Chat history API
- Logging and error handling
- Swagger API documentation

---

## Tech Stack

- Python
- FastAPI
- Groq LLM
- JSON (Mock ERP Data)
- SQLite (Conversation Memory)
- REST APIs

---

## Project Structure

```
School-AI-Assistant/
│
├── app/
│   ├── agents/
│   ├── services/
│   ├── tools/
│   ├── memory/
│   ├── models/
│   ├── utils/
│   └── main.py
│
├── mock_data/
│   ├── attendance.json
│   ├── marks.json
│   ├── fees.json
│   ├── homework.json
│   └── timetable.json
│
├── logs/
├── requirements.txt
├── README.md
├── architecture_diagram.png
└── .env.example
```

---

## Installation & Setup

### Clone Repository

```bash
git clone <repository-url>
cd School-AI-Assistant
```

### Create Virtual Environment

```bash
python -m venv .venv
```

### Activate Virtual Environment

Windows

```bash
.venv\Scripts\activate
```

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Configure Environment Variables

Create a `.env` file in the project root.

Example:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL_NAME=llama-3.3-70b-versatile
```

### Run the Application

```bash
python -m uvicorn app.main:app --reload
```

---

## API Documentation

Swagger UI

```
http://127.0.0.1:8000/docs
```

---

## Sample Queries

- Show my attendance.
- Show my Mathematics marks.
- Have I paid this month's fees?
- Show today's homework.
- Show tomorrow's timetable.
- Which subject has the highest score?
- Show my attendance, marks, and pending fees.
- Summarize my academic performance this semester.

---

## AI Workflow

User Query

↓

Intent Detection

↓

Agent Planning

↓

Tool Selection

↓

ERP Service Execution

↓

Mock Data Retrieval

↓

Conversation Memory

↓

Structured JSON Response

---

## Error Handling

The application handles:

- Empty requests
- Invalid student IDs
- Missing records
- Invalid queries
- Tool failures
- Unexpected exceptions

---

## Future Enhancements

- Real ERP database integration
- Authentication & authorization
- Parent dashboard
- Notifications
- Student performance analytics
- Exam planner
- Attendance prediction

---

## Author

**Sushma C Sarganachari**

MCA Graduate | Python | FastAPI | AI Applications