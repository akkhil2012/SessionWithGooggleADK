"""
FastAPI wrapper around a Google ADK Runner using InMemorySessionService.

This is the piece the Android APK talks to.

Endpoints:
  POST /chat            -> send a message, get the agent's reply
  GET  /sessions/{uid}  -> list session ids for a user (debug/demo)
  GET  /health          -> liveness check

InMemorySessionService semantics worth demoing on stage / on YouTube:
  * Sessions live in process memory only — restart the server, history is gone.
  * create_session / get_session are async.
  * The Runner appends every user + agent event to the session automatically,
    which is what gives the agent multi-turn memory.

Run:
  pip install -r requirements.txt
  cp .env.example .env   # put your OpenRouter key in it
  uvicorn main:app --host 0.0.0.0 --port 8000
"""

import uuid

from dotenv import load_dotenv

load_dotenv()  # must run before agent.py reads env vars

from fastapi import FastAPI
from pydantic import BaseModel
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from agent import root_agent

APP_NAME = "edge_chat"

# ---- The star of the show -------------------------------------------------
session_service = InMemorySessionService()
# ---------------------------------------------------------------------------

runner = Runner(
    agent=root_agent,
    app_name=APP_NAME,
    session_service=session_service,
)

app = FastAPI(title="ADK EdgeChat Backend")


class ChatRequest(BaseModel):
    user_id: str
    message: str
    session_id: str | None = None  # omit to start a new session


class ChatResponse(BaseModel):
    session_id: str
    reply: str


@app.get("/health")
async def health():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    # 1. Resolve or create the session in the InMemorySessionService
    session_id = req.session_id or str(uuid.uuid4())

    existing = await session_service.get_session(
        app_name=APP_NAME, user_id=req.user_id, session_id=session_id
    )
    if existing is None:
        await session_service.create_session(
            app_name=APP_NAME,
            user_id=req.user_id,
            session_id=session_id,
            state={},  # you can seed session state here
        )

    # 2. Run the agent. The Runner reads prior events from the session
    #    (multi-turn memory) and appends this turn's events back into it.
    content = types.Content(role="user", parts=[types.Part(text=req.message)])

    reply_text = ""
    async for event in runner.run_async(
        user_id=req.user_id,
        session_id=session_id,
        new_message=content,
    ):
        if event.is_final_response() and event.content and event.content.parts:
            reply_text = "".join(
                p.text for p in event.content.parts if p.text
            )

    return ChatResponse(session_id=session_id, reply=reply_text)


@app.get("/sessions/{user_id}")
async def list_sessions(user_id: str):
    """Peek inside the InMemorySessionService — handy for demos."""
    resp = await session_service.list_sessions(
        app_name=APP_NAME, user_id=user_id
    )
    return {
        "user_id": user_id,
        "sessions": [
            {"id": s.id, "event_count": len(s.events) if s.events else 0}
            for s in resp.sessions
        ],
    }
