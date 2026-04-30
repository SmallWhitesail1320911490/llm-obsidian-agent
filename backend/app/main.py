from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

from fastapi import BackgroundTasks, FastAPI, HTTPException, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.ark_client import ArkClient
from app.distillation import DistillationDecision, decide_distillation
from app.organizer import KnowledgeOrganizer
from app.settings import AppSettings, redact_settings, save_settings_env
from app.storage import Storage


class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    session_id: int | None = None


class ChatResponse(BaseModel):
    session_id: int
    answer: str
    organize_job_id: int
    distillation: dict[str, str | float]


class SettingsUpdate(BaseModel):
    ark_api_key: str | None = None
    ark_base_url: str
    ark_model: str
    obsidian_vault_path: str
    managed_folder: str
    chat_history_limit: int = Field(ge=1, le=100)


def create_app(settings: AppSettings | None = None, ark_client: Any | None = None) -> FastAPI:
    resolved_settings = settings or AppSettings()
    storage = Storage(resolved_settings.database_path)
    storage.init()
    client = ark_client or ArkClient(resolved_settings)
    organizer = KnowledgeOrganizer(
        resolved_settings.obsidian_vault_path,
        storage,
        client,
        managed_folder=resolved_settings.managed_folder,
    )

    app = FastAPI(title="LLM Obsidian Agent", version="0.1.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://127.0.0.1:5174"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health")
    def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/api/settings")
    def get_settings() -> dict[str, Any]:
        return redact_settings(resolved_settings)

    @app.put("/api/settings")
    def update_settings(request: SettingsUpdate) -> dict[str, Any]:
        nonlocal client, organizer
        if request.ark_api_key is not None and request.ark_api_key.strip():
            resolved_settings.ark_api_key = request.ark_api_key.strip()
        resolved_settings.ark_base_url = request.ark_base_url.strip()
        resolved_settings.ark_model = request.ark_model.strip()
        resolved_settings.obsidian_vault_path = Path(request.obsidian_vault_path)
        resolved_settings.managed_folder = request.managed_folder.strip() or "LLM学习体系"
        resolved_settings.chat_history_limit = request.chat_history_limit
        save_settings_env(resolved_settings, request.ark_api_key if request.ark_api_key else None)
        client = ArkClient(resolved_settings)
        organizer = KnowledgeOrganizer(
            resolved_settings.obsidian_vault_path,
            storage,
            client,
            managed_folder=resolved_settings.managed_folder,
        )
        app.state.settings = resolved_settings
        app.state.ark_client = client
        app.state.organizer = organizer
        return redact_settings(resolved_settings)

    @app.get("/api/sessions")
    def list_sessions() -> list[dict[str, Any]]:
        return [session.__dict__ for session in storage.list_sessions()]

    @app.get("/api/sessions/{session_id}")
    def get_session(session_id: int) -> dict[str, Any]:
        session = storage.get_session(session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="Session not found")
        return {
            **session.__dict__,
            "messages": [message.__dict__ for message in storage.list_messages(session_id)],
        }

    @app.delete("/api/sessions/{session_id}", status_code=204)
    def delete_session(session_id: int) -> Response:
        if not storage.delete_session(session_id):
            raise HTTPException(status_code=404, detail="Session not found")
        return Response(status_code=204)

    @app.get("/api/organize/jobs/{job_id}")
    def get_organize_job(job_id: int) -> dict[str, Any]:
        job = storage.get_organize_job(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Organize job not found")
        return job.__dict__

    @app.get("/api/organize/jobs")
    def list_organize_jobs() -> list[dict[str, Any]]:
        jobs = []
        for job in storage.list_organize_jobs():
            session = storage.get_session(job.session_id)
            user = storage.get_message(job.user_message_id)
            jobs.append(
                {
                    **job.__dict__,
                    "session_title": session.title if session else "已删除会话",
                    "user_preview": user.content[:120] if user else "",
                }
            )
        return jobs

    @app.get("/api/knowledge/articles")
    def list_knowledge_articles() -> list[dict[str, Any]]:
        articles = []
        for article in storage.list_topic_articles():
            full_path = resolved_settings.obsidian_vault_path / article.path
            articles.append(
                {
                    **article.__dict__,
                    "exists": full_path.exists(),
                    "size": full_path.stat().st_size if full_path.exists() else 0,
                }
            )
        return articles

    @app.post("/api/organize/jobs/{job_id}/save")
    def save_organize_job(job_id: int) -> dict[str, Any]:
        job = storage.get_organize_job(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Organize job not found")
        if job.status == "success":
            return job.__dict__
        return organizer.organize_job(job_id).__dict__

    @app.post("/api/organize/jobs/{job_id}/skip")
    def skip_organize_job(job_id: int) -> dict[str, Any]:
        job = storage.get_organize_job(job_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Organize job not found")
        return storage.update_organize_job(job_id, status="skipped", error="用户手动跳过沉淀").__dict__

    @app.post("/api/chat", response_model=ChatResponse)
    def chat(request: ChatRequest, background_tasks: BackgroundTasks) -> ChatResponse:
        session = storage.get_session(request.session_id) if request.session_id else None
        if request.session_id and session is None:
            raise HTTPException(status_code=404, detail="Session not found")
        if session is None:
            session = storage.create_session(_title_from_message(request.message))

        user_message = storage.add_message(session.id, "user", request.message)
        history = _chat_history(storage, session.id, resolved_settings.chat_history_limit)
        try:
            answer = client.complete(
                [
                    {"role": "system", "content": "你是一个清晰、可靠的中文学习助手。回答要有结构，避免无依据编造。"},
                    *history,
                ]
            )
        except Exception as exc:
            raise HTTPException(status_code=502, detail=str(exc)) from exc

        assistant_message = storage.add_message(session.id, "assistant", answer)
        distillation = decide_distillation(request.message, answer)
        job = _create_job_for_decision(storage, session.id, user_message.id, assistant_message.id, distillation)
        if distillation.decision == "save":
            background_tasks.add_task(organizer.organize_job, job.id)
        return ChatResponse(
            session_id=session.id,
            answer=answer,
            organize_job_id=job.id,
            distillation=_decision_payload(distillation),
        )

    @app.post("/api/chat/stream")
    def chat_stream(request: ChatRequest) -> StreamingResponse:
        session = storage.get_session(request.session_id) if request.session_id else None
        if request.session_id and session is None:
            raise HTTPException(status_code=404, detail="Session not found")
        if session is None:
            session = storage.create_session(_title_from_message(request.message))

        user_message = storage.add_message(session.id, "user", request.message)
        messages = [
            {"role": "system", "content": "你是一个清晰、可靠的中文学习助手。回答要有结构，避免无依据编造。"},
            *_chat_history(storage, session.id, resolved_settings.chat_history_limit),
        ]

        def generate():
            chunks: list[str] = []
            try:
                for chunk in _stream_answer(client, messages):
                    chunks.append(chunk)
                    yield _sse("delta", {"content": chunk})
            except Exception as exc:
                yield _sse("error", {"message": str(exc)})
                return

            answer = "".join(chunks)
            assistant_message = storage.add_message(session.id, "assistant", answer)
            distillation = decide_distillation(request.message, answer)
            job = _create_job_for_decision(storage, session.id, user_message.id, assistant_message.id, distillation)
            if distillation.decision == "save":
                threading.Thread(target=organizer.organize_job, args=(job.id,), daemon=True).start()
            yield _sse(
                "meta",
                {
                    "session_id": session.id,
                    "organize_job_id": job.id,
                    "distillation": _decision_payload(distillation),
                },
            )
            yield _sse("done", {})

        return StreamingResponse(generate(), media_type="text/event-stream")

    app.state.settings = resolved_settings
    app.state.storage = storage
    app.state.ark_client = client
    app.state.organizer = organizer
    return app


def _title_from_message(message: str) -> str:
    compact = " ".join(message.strip().split())
    return compact[:40] or "新会话"


def _chat_history(storage: Storage, session_id: int, limit: int) -> list[dict[str, str]]:
    messages = [
        message
        for message in storage.list_messages(session_id)
        if message.role in {"user", "assistant"}
    ]
    if limit > 0:
        messages = messages[-limit:]
    return [{"role": message.role, "content": message.content} for message in messages]


def _stream_answer(client: Any, messages: list[dict[str, str]]):
    if hasattr(client, "stream_complete"):
        yield from client.stream_complete(messages)
        return
    yield client.complete(messages)


def _sse(event: str, payload: dict[str, Any]) -> str:
    return f"event: {event}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n"


def _create_job_for_decision(
    storage: Storage,
    session_id: int,
    user_message_id: int,
    assistant_message_id: int,
    decision: DistillationDecision,
):
    status = "pending"
    if decision.decision == "skip":
        status = "skipped"
    elif decision.decision == "candidate":
        status = "candidate"
    return storage.create_organize_job(
        session_id,
        user_message_id,
        assistant_message_id,
        status=status,
        decision=decision.decision,
        decision_reason=decision.reason,
        decision_confidence=decision.confidence,
    )


def _decision_payload(decision: DistillationDecision) -> dict[str, str | float]:
    return {
        "decision": decision.decision,
        "reason": decision.reason,
        "confidence": decision.confidence,
    }


app = create_app()
