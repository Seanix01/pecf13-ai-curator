"""AI-куратор бэкенд (FastAPI).

POST /ask                 — главная ручка, возвращает ответ куратора
GET  /health              — liveness
GET  /schedule            — fake-расписание из LMS stub
GET  /lesson/{id}         — инфо по конкретному уроку
GET  /admin/stats         — агрегированные метрики (за токеном)
GET  /admin/logs          — последние взаимодействия (за токеном)
"""
from __future__ import annotations

import os
import time
import uuid
import logging
from pathlib import Path
from typing import List, Literal, Optional

import numpy as np
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from openai import OpenAI
from pydantic import BaseModel, Field, field_validator

from .cache import ResponseCache
from .db_logger import DatabaseLogger
from .lms_stub import find_lesson_by_id, load_schedule
from .prompts import build_system_prompt
from .rag import load_index, search


BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("curator")

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise RuntimeError("OPENAI_API_KEY missing")
GENERATION_MODEL = os.getenv("GENERATION_MODEL", "gpt-4o-mini")
EMBEDDING_MODEL = os.getenv("EMBEDDING_MODEL", "text-embedding-3-small")
ADMIN_TOKEN = os.getenv("ADMIN_TOKEN", "")
DB_PATH = Path(os.getenv("DB_PATH", "/tmp/curator_logs.db"))

ALLOWED_ORIGINS = [
    o.strip()
    for o in os.getenv(
        "ALLOWED_ORIGINS",
        "http://localhost:8501,http://127.0.0.1:8501,https://seanix01.github.io",
    ).split(",")
    if o.strip()
]

INDEX_PATH = BASE_DIR / "data" / "faiss_index.bin"
META_PATH = BASE_DIR / "data" / "metadata.npy"

client = OpenAI(api_key=OPENAI_API_KEY)
faiss_index, metadata = load_index(INDEX_PATH, META_PATH)
db = DatabaseLogger(DB_PATH)
cache = ResponseCache(max_size=512)
log.info("index=%d chunks, db=%s", len(metadata), DB_PATH)

app = FastAPI(title="AI Curator — Zerocoder Course", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*", "X-Admin-Token"],
)


class Turn(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class AskRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000)
    student_level: Literal["beginner", "advanced"] = "beginner"
    module_filter: Optional[str] = Field(default=None, max_length=16)
    history: List[Turn] = Field(default_factory=list, max_length=12)
    student_id: Optional[str] = Field(default=None, max_length=64)
    top_k: int = Field(default=4, ge=1, le=8)

    @field_validator("message")
    @classmethod
    def strip_msg(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("empty message")
        return v


class Source(BaseModel):
    lesson_id: str
    title: str
    module: str
    level: str
    type: str
    distance: float


class AskResponse(BaseModel):
    answer: str
    sources: List[Source]
    request_id: str
    latency_ms: int
    from_cache: bool


def _embed(text: str) -> np.ndarray:
    resp = client.embeddings.create(model=EMBEDDING_MODEL, input=[text])
    return np.array([resp.data[0].embedding], dtype="float32")


def _require_admin(tok: Optional[str]) -> None:
    if not ADMIN_TOKEN:
        raise HTTPException(503, "admin disabled (ADMIN_TOKEN not set)")
    if tok != ADMIN_TOKEN:
        raise HTTPException(401, "bad admin token")


@app.post("/ask", response_model=AskResponse)
async def ask(req: AskRequest) -> AskResponse:
    rid = uuid.uuid4().hex[:8]
    t0 = time.monotonic()
    cache_key = req.message if not req.history else None

    log.info(
        "REQ %s q=%r level=%s filter=%s history=%d student=%s",
        rid, req.message[:80], req.student_level, req.module_filter,
        len(req.history), req.student_id,
    )

    cached = cache.get(cache_key, req.student_level) if cache_key else None
    if cached is not None:
        latency = int((time.monotonic() - t0) * 1000)
        db.log(
            query=req.message, response=cached, request_id=rid,
            student_id=req.student_id, student_level=req.student_level,
            from_cache=True, response_time_ms=latency,
        )
        log.info("RES %s CACHE-HIT %dms", rid, latency)
        return AskResponse(
            answer=cached, sources=[], request_id=rid,
            latency_ms=latency, from_cache=True,
        )

    try:
        qvec = _embed(req.message)
        hits = search(
            faiss_index, metadata, qvec, k=req.top_k,
            module_filter=req.module_filter, level_filter=None,
        )
    except Exception as e:
        log.exception("RAG error %s", rid)
        raise HTTPException(502, f"RAG error: {e}") from e

    context_block = "\n\n".join(
        f"[{h['lesson_id']} | {h['module']} | {h['level']}]\n{h['text']}"
        for h in hits
    )

    messages: list[dict] = [{"role": "system", "content": build_system_prompt(req.student_level)}]
    for turn in req.history[-6:]:
        messages.append({"role": turn.role, "content": turn.content})
    messages.append(
        {
            "role": "user",
            "content": (
                f"Вопрос студента: {req.message}\n\n"
                f"Контекст из материалов курса:\n{context_block}"
            ),
        }
    )

    try:
        completion = client.chat.completions.create(
            model=GENERATION_MODEL, messages=messages, temperature=0.3,
        )
        answer = completion.choices[0].message.content or ""
    except Exception as e:
        log.exception("LLM error %s", rid)
        raise HTTPException(502, f"LLM error: {e}") from e

    latency = int((time.monotonic() - t0) * 1000)
    top_lesson = hits[0]["lesson_id"] if hits else None
    top_dist = hits[0]["distance"] if hits else None

    if cache_key is not None:
        cache.set(cache_key, req.student_level, answer)
    db.log(
        query=req.message, response=answer, request_id=rid,
        student_id=req.student_id, student_level=req.student_level,
        module_filter=req.module_filter, from_cache=False,
        response_time_ms=latency, top_lesson_id=top_lesson, top_distance=top_dist,
    )
    log.info("RES %s %dms top=%s dist=%s", rid, latency, top_lesson,
             round(top_dist, 3) if top_dist else "-")

    return AskResponse(
        answer=answer,
        sources=[Source(**{k: v for k, v in h.items() if k != "text" and k != "chunk_idx"}) for h in hits],
        request_id=rid, latency_ms=latency, from_cache=False,
    )


@app.get("/health")
async def health() -> dict:
    return {
        "status": "ok",
        "version": app.version,
        "chunks_indexed": int(len(metadata)),
        "model": GENERATION_MODEL,
    }


@app.get("/schedule")
async def schedule() -> dict:
    return load_schedule()


@app.get("/lesson/{lesson_id}")
async def lesson_info(lesson_id: str) -> dict:
    info = find_lesson_by_id(lesson_id)
    if not info:
        raise HTTPException(404, f"lesson {lesson_id} not found")
    return info


@app.get("/admin/stats")
async def admin_stats(x_admin_token: Optional[str] = Header(default=None)) -> dict:
    _require_admin(x_admin_token)
    return {"db": db.stats(), "cache": cache.stats()}


@app.get("/admin/logs")
async def admin_logs(
    limit: int = 50,
    x_admin_token: Optional[str] = Header(default=None),
) -> dict:
    _require_admin(x_admin_token)
    return {"items": db.recent(limit=limit)}
