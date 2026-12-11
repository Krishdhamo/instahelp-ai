import os
import sys
import threading
from typing import Any, Dict, List

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field, field_validator

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

# Load environment variables (e.g. GROQ_API_KEY) before importing agent modules
load_dotenv(os.path.join(BACKEND_DIR, ".env"))
load_dotenv()

from agent.orchestrator import get_agent_executor  # noqa: E402

app = FastAPI(
    title="AI Customer Support Assistant API",
    description="FastAPI orchestrator that routes user queries to a Groq LLM with RAG and custom JSON tools.",
    version="1.0",
)

# Enable CORS for the React Frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Store simple in-memory session history for demonstration
# In production, use Redis or a Database
sessions: Dict[str, List[Any]] = {}
_sessions_lock = threading.Lock()
_executor_lock = threading.Lock()
agent_executor = None


def get_or_create_executor():
    global agent_executor
    if agent_executor is None:
        with _executor_lock:
            if agent_executor is None:
                agent_executor = get_agent_executor()
    return agent_executor


class ChatRequest(BaseModel):
    session_id: str = Field(..., min_length=1)
    message: str = Field(..., min_length=1)

    @field_validator("session_id", "message")
    @classmethod
    def must_not_be_blank(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Field cannot be empty or whitespace.")
        return stripped


class ChatResponse(BaseModel):
    response: str


@app.get("/")
def read_root():
    return {
        "message": "Welcome to InstaHelp AI! Please visit http://127.0.0.1:8000/docs to view the API UI."
    }


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat_endpoint(request: ChatRequest):
    with _sessions_lock:
        chat_history = list(sessions.get(request.session_id, []))

    try:
        executor = get_or_create_executor()
        result = executor.invoke({
            "input": request.message,
            "chat_history": chat_history,
        })
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Assistant error: {str(e)}")

    output = result.get("output") or "I'm sorry, I could not process that request."

    with _sessions_lock:
        updated_history = list(sessions.get(request.session_id, []))
        updated_history.append(("human", request.message))
        updated_history.append(("ai", output))
        # Keep only the last 10 messages (5 turns) for context
        sessions[request.session_id] = updated_history[-10:]

    return ChatResponse(response=output)
