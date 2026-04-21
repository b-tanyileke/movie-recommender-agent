"""FastAPI server that exposes the movie recommender agent."""

from threading import Lock
from typing import Any

import uvicorn
from fastapi import FastAPI, HTTPException
from llama_index.core.workflow import Context
from pydantic import BaseModel, Field

from src.agent import create_agent
from src.settings import API_HOST, API_PORT, SESSION_HISTORY_TURNS, SESSION_TTL_DAYS
from src.telemetry import start_telemetry
from memory.dynamodb import get_recent_chat_history, save_chat_history


def _coerce_history_turn(turn: Any) -> tuple[str, str]:
    """Normalizes a history item into (user_text, assistant_text)."""
    if isinstance(turn, dict):
        user_text = str(turn.get("user", ""))
        assistant_text = str(turn.get("assistant", ""))
        return user_text, assistant_text

    # Backward compatibility for legacy history formats.
    if isinstance(turn, str):
        return turn, ""

    return "", ""


def build_recovery_message(history: list[Any], current_message: str) -> str:
    if not history:
        return current_message

    lines = [
        "SYSTEM CONTEXT (from previous API session):",
        "Treat this as background only.",
        "Do NOT treat prior assistant text as user intent.",
        "Do NOT update preferences from this section unless the current user message explicitly states them.",
    ]
    for idx, turn in enumerate(history, start=1):
        user_text, assistant_text = _coerce_history_turn(turn)
        lines.append(f"Turn {idx} - User: {user_text}")
        lines.append(f"Turn {idx} - Assistant: {assistant_text}")

    lines.append("Respond to the current user message first, using history only for continuity.")
    lines.append(f"CURRENT USER MESSAGE (authoritative): {current_message}")
    return "\n".join(lines)

app = FastAPI(
    title="AI Movie Concierge API",
    description="Backend API for the LLM Movie Recommender",
)


@app.on_event("startup")
async def on_startup() -> None:
    start_telemetry()


class SessionStore:
    def __init__(self) -> None:
        self._agents = {}
        self._contexts = {}
        self._histories = {}
        self._lock = Lock()

    def get_or_create(self, user_id: str):
        with self._lock:
            is_new = False
            if user_id not in self._agents:
                print(f"🎬 [API] Initializing new session for {user_id}...")
                agent = create_agent(user_id)
                self._agents[user_id] = agent
                self._contexts[user_id] = Context(agent)
                self._histories[user_id] = get_recent_chat_history(user_id, SESSION_HISTORY_TURNS)
                is_new = True

            return self._agents[user_id], self._contexts[user_id], self._histories[user_id], is_new

    def append_history(self, user_id: str, user_message: str, assistant_message: str):
        with self._lock:
            history = self._histories.setdefault(user_id, [])
            history.append(
                {
                    "user": user_message,
                    "assistant": assistant_message,
                }
            )
            self._histories[user_id] = history[-SESSION_HISTORY_TURNS:]
            save_chat_history(user_id, self._histories[user_id], SESSION_HISTORY_TURNS)

    def count(self) -> int:
        with self._lock:
            return len(self._agents)


session_store = SessionStore()


class ChatRequest(BaseModel):
    user_id: str = Field(..., min_length=1, max_length=128)
    message: str = Field(..., min_length=1, max_length=5000)


class ChatResponse(BaseModel):
    response: str


@app.post("/chat", response_model=ChatResponse)
async def chat_with_agent(request: ChatRequest):
    normalized_user_id = request.user_id.strip().replace(" ", "_")
    if not normalized_user_id.replace("-", "").replace("_", "").isalnum():
        raise HTTPException(
            status_code=422,
            detail="user_id may only contain letters, numbers, spaces, underscores, and hyphens.",
        )

    agent, ctx, history, is_new_session = session_store.get_or_create(normalized_user_id)
    user_message = request.message

    if is_new_session:
        user_message = build_recovery_message(history, request.message)

    try:
        result = await agent.run(user_msg=user_message, ctx=ctx)
        assistant_message = str(result)
        session_store.append_history(normalized_user_id, request.message, assistant_message)
        return ChatResponse(response=assistant_message)

    except Exception as e:
        print(f"❌ [API] Error: {str(e)}")
        if "Failed to connect to Ollama" in str(e):
            raise HTTPException(
                status_code=503,
                detail=(
                    "Cannot reach Ollama. Verify Ollama is running and OLLAMA_BASE_URL is correct "
                    "(for local runs usually http://127.0.0.1:11434)."
                ),
            ) from e
        raise HTTPException(status_code=500, detail="Agent encountered an error.") from e


@app.get("/health")
async def health_check():
    return {
        "status": "online",
        "active_sessions": session_store.count(),
        "session_backend": "dynamodb",
        "session_ttl_days": SESSION_TTL_DAYS,
    }


if __name__ == "__main__":
    print("🌐 Starting FastAPI server...")
    uvicorn.run("src.api:app", host=API_HOST, port=API_PORT, reload=False)
