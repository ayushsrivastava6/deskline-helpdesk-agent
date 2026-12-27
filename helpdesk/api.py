import asyncio
from contextlib import asynccontextmanager
import os
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from helpdesk.agent import make_agent
from helpdesk.db import initialize, search


@asynccontextmanager
async def lifespan(app):
    await asyncio.to_thread(initialize)
    app.state.agent = make_agent(search)
    yield


app = FastAPI(title="HR/IT Helpdesk", lifespan=lifespan)


class Query(BaseModel):
    question: str = Field(min_length=1, max_length=1200)
    confirmed: bool = False


@app.post("/api/ask")
async def ask(query: Query):
    try:
        result = await app.state.agent.ainvoke({"question": query.question, "employee_id": os.getenv("DEMO_EMPLOYEE_ID", "E102"), "confirmed": query.confirmed})
        return {key: result[key] for key in ("answer", "sources", "route", "needs_confirmation")}
    except Exception as exc:
        raise HTTPException(503, "Helpdesk temporarily unavailable. Please retry.") from exc


@app.get("/api/health")
def health():
    return {"status": "ok"}


app.mount("/", StaticFiles(directory=Path(__file__).parent.parent / "web", html=True), name="web")

