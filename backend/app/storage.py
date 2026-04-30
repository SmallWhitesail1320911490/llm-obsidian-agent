from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


@dataclass(frozen=True)
class Session:
    id: int
    title: str
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class Message:
    id: int
    session_id: int
    role: str
    content: str
    created_at: str


@dataclass(frozen=True)
class OrganizeJob:
    id: int
    session_id: int
    user_message_id: int
    assistant_message_id: int
    status: str
    article_path: str | None
    error: str | None
    decision: str
    decision_reason: str
    decision_confidence: float
    created_at: str
    updated_at: str


@dataclass(frozen=True)
class TopicArticle:
    id: int
    topic: str
    path: str
    created_at: str
    updated_at: str


class Storage:
    def __init__(self, database_path: Path | str) -> None:
        self.database_path = Path(database_path)

    def init(self) -> None:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS messages (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER NOT NULL,
                    role TEXT NOT NULL CHECK(role IN ('user', 'assistant', 'system')),
                    content TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(session_id) REFERENCES sessions(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS organize_jobs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_id INTEGER NOT NULL,
                    user_message_id INTEGER NOT NULL,
                    assistant_message_id INTEGER NOT NULL,
                    status TEXT NOT NULL,
                    article_path TEXT,
                    error TEXT,
                    decision TEXT NOT NULL DEFAULT 'save',
                    decision_reason TEXT NOT NULL DEFAULT '',
                    decision_confidence REAL NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(session_id) REFERENCES sessions(id) ON DELETE CASCADE,
                    FOREIGN KEY(user_message_id) REFERENCES messages(id) ON DELETE CASCADE,
                    FOREIGN KEY(assistant_message_id) REFERENCES messages(id) ON DELETE CASCADE
                );

                CREATE TABLE IF NOT EXISTS topic_articles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    topic TEXT NOT NULL UNIQUE,
                    path TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                );
                """
            )
            self._ensure_column(conn, "organize_jobs", "decision", "TEXT NOT NULL DEFAULT 'save'")
            self._ensure_column(conn, "organize_jobs", "decision_reason", "TEXT NOT NULL DEFAULT ''")
            self._ensure_column(conn, "organize_jobs", "decision_confidence", "REAL NOT NULL DEFAULT 0")

    def create_session(self, title: str) -> Session:
        now = utc_now()
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO sessions (title, created_at, updated_at) VALUES (?, ?, ?)",
                (title.strip() or "新会话", now, now),
            )
            return self.get_session(int(cursor.lastrowid), conn=conn)  # type: ignore[return-value]

    def get_session(self, session_id: int, conn: sqlite3.Connection | None = None) -> Session | None:
        return self._with_conn(conn, lambda active: self._fetch_one(active, "SELECT * FROM sessions WHERE id = ?", (session_id,), Session))

    def list_sessions(self) -> list[Session]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM sessions ORDER BY updated_at DESC, id DESC").fetchall()
            return [self._to_dataclass(row, Session) for row in rows]

    def delete_session(self, session_id: int) -> bool:
        with self._connect() as conn:
            cursor = conn.execute("DELETE FROM sessions WHERE id = ?", (session_id,))
            return cursor.rowcount > 0

    def add_message(self, session_id: int, role: str, content: str) -> Message:
        now = utc_now()
        with self._connect() as conn:
            cursor = conn.execute(
                "INSERT INTO messages (session_id, role, content, created_at) VALUES (?, ?, ?, ?)",
                (session_id, role, content, now),
            )
            conn.execute("UPDATE sessions SET updated_at = ? WHERE id = ?", (now, session_id))
            return self.get_message(int(cursor.lastrowid), conn=conn)  # type: ignore[return-value]

    def get_message(self, message_id: int, conn: sqlite3.Connection | None = None) -> Message | None:
        return self._with_conn(conn, lambda active: self._fetch_one(active, "SELECT * FROM messages WHERE id = ?", (message_id,), Message))

    def list_messages(self, session_id: int) -> list[Message]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM messages WHERE session_id = ? ORDER BY id ASC", (session_id,)).fetchall()
            return [self._to_dataclass(row, Message) for row in rows]

    def create_organize_job(
        self,
        session_id: int,
        user_message_id: int,
        assistant_message_id: int,
        *,
        status: str = "pending",
        decision: str = "save",
        decision_reason: str = "",
        decision_confidence: float = 0,
    ) -> OrganizeJob:
        now = utc_now()
        with self._connect() as conn:
            cursor = conn.execute(
                """
                INSERT INTO organize_jobs
                    (
                        session_id, user_message_id, assistant_message_id, status,
                        decision, decision_reason, decision_confidence,
                        created_at, updated_at
                    )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_id,
                    user_message_id,
                    assistant_message_id,
                    status,
                    decision,
                    decision_reason,
                    decision_confidence,
                    now,
                    now,
                ),
            )
            return self.get_organize_job(int(cursor.lastrowid), conn=conn)  # type: ignore[return-value]

    def get_organize_job(self, job_id: int, conn: sqlite3.Connection | None = None) -> OrganizeJob | None:
        return self._with_conn(conn, lambda active: self._fetch_one(active, "SELECT * FROM organize_jobs WHERE id = ?", (job_id,), OrganizeJob))

    def list_organize_jobs(self, limit: int = 50) -> list[OrganizeJob]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT * FROM organize_jobs ORDER BY updated_at DESC, id DESC LIMIT ?",
                (limit,),
            ).fetchall()
            return [self._to_dataclass(row, OrganizeJob) for row in rows]

    def update_organize_job(
        self,
        job_id: int,
        *,
        status: str,
        article_path: str | None = None,
        error: str | None = None,
    ) -> OrganizeJob:
        now = utc_now()
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE organize_jobs
                SET status = ?, article_path = COALESCE(?, article_path), error = ?, updated_at = ?
                WHERE id = ?
                """,
                (status, article_path, error, now, job_id),
            )
            return self.get_organize_job(job_id, conn=conn)  # type: ignore[return-value]

    def upsert_topic_article(self, topic: str, path: str) -> TopicArticle:
        now = utc_now()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO topic_articles (topic, path, created_at, updated_at)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(topic) DO UPDATE SET path = excluded.path, updated_at = excluded.updated_at
                """,
                (topic, path, now, now),
            )
            return self.get_topic_article(topic, conn=conn)  # type: ignore[return-value]

    def get_topic_article(self, topic: str, conn: sqlite3.Connection | None = None) -> TopicArticle | None:
        return self._with_conn(
            conn,
            lambda active: self._fetch_one(active, "SELECT * FROM topic_articles WHERE topic = ?", (topic,), TopicArticle),
        )

    def list_topic_articles(self) -> list[TopicArticle]:
        with self._connect() as conn:
            rows = conn.execute("SELECT * FROM topic_articles ORDER BY topic ASC").fetchall()
            return [self._to_dataclass(row, TopicArticle) for row in rows]

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.database_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _with_conn(self, conn: sqlite3.Connection | None, func: Any) -> Any:
        if conn is not None:
            return func(conn)
        with self._connect() as active:
            return func(active)

    def _fetch_one(self, conn: sqlite3.Connection, sql: str, params: tuple[Any, ...], model: type[Any]) -> Any | None:
        row = conn.execute(sql, params).fetchone()
        if row is None:
            return None
        return self._to_dataclass(row, model)

    def _to_dataclass(self, row: sqlite3.Row, model: type[Any]) -> Any:
        return model(**{key: row[key] for key in row.keys()})

    def _ensure_column(self, conn: sqlite3.Connection, table: str, column: str, definition: str) -> None:
        columns = {row["name"] for row in conn.execute(f"PRAGMA table_info({table})").fetchall()}
        if column not in columns:
            conn.execute(f"ALTER TABLE {table} ADD COLUMN {column} {definition}")
