import hashlib
import os
import secrets
from dataclasses import dataclass
from typing import Optional

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

load_dotenv()


def hash_api_key(api_key: str) -> str:
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()


@dataclass
class UserRecord:
    user_id: str
    username: str
    api_key_hash: str
    request_count: int = 0


class InMemoryDatabase:
    def __init__(self, users=None, sessions=None):
        self.users = users if users is not None else {}
        self.sessions = sessions if sessions is not None else {
            "demo": [{"role": "assistant", "content": "Demo session ready."}]
        }

    async def get_user_by_key_hash(self, key_hash: str) -> Optional[UserRecord]:
        for user in self.users.values():
            if secrets.compare_digest(user.api_key_hash, key_hash):
                return user
        return None

    async def increment_request_count(self, user_id: str):
        self.users[user_id].request_count += 1

    async def get_session(self, session_id: str):
        return self.sessions.get(session_id)

    async def add_message(self, session_id: str, role: str, content: str):
        self.sessions[session_id].append({"role": role, "content": content})


class MockLLMClient:
    async def generate(self, message: str) -> str:
        return f"Mock Gemini response: {message}"


class ChatRequest(BaseModel):
    session_id: str = Field(min_length=1, max_length=100)
    message: str = Field(min_length=1, max_length=5000)


def build_default_database():
    key1 = os.getenv("USER1_API_KEY", "demo-user1-key-change-me")
    key2 = os.getenv("USER2_API_KEY", "demo-user2-key-change-me")
    users = {
        "user1": UserRecord("user1", "Alice", hash_api_key(key1)),
        "user2": UserRecord("user2", "Bob", hash_api_key(key2)),
    }
    return InMemoryDatabase(users=users)


async def get_db():
    return app.state.db


async def get_llm_client():
    return app.state.llm_client


async def verify_api_key(
    x_api_key: Optional[str] = Header(default=None, alias="x-api-key"),
    db: InMemoryDatabase = Depends(get_db),
):
    if not x_api_key:
        raise HTTPException(status_code=401, detail="API key missing")
    candidate_hash = hash_api_key(x_api_key)
    user = await db.get_user_by_key_hash(candidate_hash)
    if user is None:
        raise HTTPException(status_code=403, detail="Invalid API key")
    await db.increment_request_count(user.user_id)
    return user


app = FastAPI(title="FastAPI API Key Authentication")
app.state.db = build_default_database()
app.state.llm_client = MockLLMClient()


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.get("/sessions/{session_id}")
async def get_session(
    session_id: str,
    user: UserRecord = Depends(verify_api_key),
    db: InMemoryDatabase = Depends(get_db),
):
    session = await db.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"session_id": session_id, "user": user.username, "messages": session}


@app.post("/chat")
async def chat(
    payload: ChatRequest,
    user: UserRecord = Depends(verify_api_key),
    db: InMemoryDatabase = Depends(get_db),
    llm=Depends(get_llm_client),
):
    session = await db.get_session(payload.session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    await db.add_message(payload.session_id, "user", payload.message)
    try:
        answer = await llm.generate(payload.message)
    except Exception:
        raise HTTPException(status_code=502, detail="Upstream LLM failure")
    await db.add_message(payload.session_id, "assistant", answer)
    return {"session_id": payload.session_id, "user": user.username, "reply": answer}


@app.get("/admin/request-counts")
async def request_counts(
    user: UserRecord = Depends(verify_api_key),
):
    return {"user_id": user.user_id, "request_count": user.request_count}
