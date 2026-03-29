"""
FlightAgent FastAPI server.

Endpoints:
  POST /ask            — ask the agent a question (supports multi-turn via session)
  POST /ingest         — re-ingest KB markdown files into ChromaDB
  GET  /health         — health check
"""

from contextlib import asynccontextmanager
from typing import Optional
import uuid

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel

from agent import ask
from ingest import ingest_all, get_collection

# ---------------------------------------------------------------------------
# In-memory session store  (session_id → message history)
# For production, swap this out for Redis or a DB
# ---------------------------------------------------------------------------

_sessions: dict[str, list[dict]] = {}

# ---------------------------------------------------------------------------
# App lifecycle
# ---------------------------------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Verify KB is populated on startup (warn if empty)
    try:
        col = get_collection()
        count = col.count()
        if count == 0:
            print("WARNING: ChromaDB knowledge base is empty. Run: python ingest.py")
        else:
            print(f"KB ready: {count} chunks loaded.")
    except Exception as e:
        print(f"WARNING: Could not check KB status: {e}")
    yield


app = FastAPI(
    title="FlightAgent",
    description="AI agent for finding cheap flights and understanding fare rules.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")

# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------

class AskRequest(BaseModel):
    question: str
    session_id: Optional[str] = None  # omit to start a new session


class AskResponse(BaseModel):
    answer: str
    session_id: str


class IngestResponse(BaseModel):
    chunks_stored: int
    message: str


# ---------------------------------------------------------------------------
# Routes

@app.get("/", include_in_schema=False)
def chat_ui():
    return FileResponse("static/index.html")
# ---------------------------------------------------------------------------

@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/ask", response_model=AskResponse)
def ask_endpoint(req: AskRequest):
    """
    Ask the flight agent a question.

    - Start a new conversation by omitting `session_id`.
    - Continue an existing conversation by passing the `session_id` from a previous response.
    - Supports both Chinese and English questions.

    Example:
        {"question": "我想从上海飞巴黎，五月份有没有便宜的日期？"}
        {"question": "Trip from PVG to CDG in May, flexible dates, economy"}
    """
    if not req.question.strip():
        raise HTTPException(status_code=400, detail="question cannot be empty")

    # Resolve or create session
    session_id = req.session_id or str(uuid.uuid4())
    history = _sessions.get(session_id, [])

    try:
        answer, updated_history = ask(req.question, history)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    _sessions[session_id] = updated_history

    return AskResponse(answer=answer, session_id=session_id)


@app.post("/ingest", response_model=IngestResponse)
def ingest_endpoint():
    """
    Re-ingest all markdown files from kb_contents/ into ChromaDB.
    Run this after adding or updating knowledge base files.
    """
    try:
        count = ingest_all()
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

    return IngestResponse(
        chunks_stored=count,
        message=f"Successfully ingested {count} chunks into ChromaDB.",
    )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("api:app", host="0.0.0.0", port=8000, reload=True)
