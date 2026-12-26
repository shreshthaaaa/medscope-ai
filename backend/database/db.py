import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from uuid import uuid4

from backend.config import DATABASE_PATH


@contextmanager
def _connect():
    DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database():
    with _connect() as connection:
        connection.execute("""
            CREATE TABLE IF NOT EXISTS research_sessions (
                id TEXT PRIMARY KEY,
                owner_id TEXT NOT NULL DEFAULT '',
                question TEXT NOT NULL,
                created_at TEXT NOT NULL,
                papers_json TEXT NOT NULL,
                strategy_json TEXT NOT NULL DEFAULT '{}',
                report TEXT
            )
        """)
        columns = {
            row["name"] for row in connection.execute("PRAGMA table_info(research_sessions)")
        }
        if "owner_id" not in columns:
            connection.execute(
                "ALTER TABLE research_sessions ADD COLUMN owner_id TEXT NOT NULL DEFAULT ''"
            )
        if "strategy_json" not in columns:
            connection.execute(
                "ALTER TABLE research_sessions ADD COLUMN strategy_json TEXT NOT NULL DEFAULT '{}'"
            )
        connection.execute("""
            CREATE TABLE IF NOT EXISTS contact_requests (
                id TEXT PRIMARY KEY,
                name TEXT NOT NULL,
                email TEXT NOT NULL,
                organization TEXT NOT NULL,
                message TEXT NOT NULL,
                created_at TEXT NOT NULL
            )
        """)


def save_contact_request(name: str, email: str, organization: str, message: str) -> str:
    request_id = str(uuid4())
    with _connect() as connection:
        connection.execute(
            "INSERT INTO contact_requests (id, name, email, organization, message, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                request_id,
                name,
                email,
                organization,
                message,
                datetime.now(timezone.utc).isoformat(),
            ),
        )
    return request_id


def save_session(question: str, papers: list[dict], strategy: dict, owner_id: str) -> str:
    session_id = str(uuid4())
    with _connect() as connection:
        connection.execute(
            "INSERT INTO research_sessions (id, owner_id, question, created_at, papers_json, strategy_json) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                session_id,
                owner_id,
                question,
                datetime.now(timezone.utc).isoformat(),
                json.dumps(papers),
                json.dumps(strategy),
            ),
        )
    return session_id


def list_sessions(owner_id: str) -> list[dict]:
    with _connect() as connection:
        rows = connection.execute(
            "SELECT id, question, created_at, papers_json, strategy_json, report "
            "FROM research_sessions WHERE owner_id = ? ORDER BY created_at DESC",
            (owner_id,),
        ).fetchall()
    return [{
        "id": row["id"],
        "question": row["question"],
        "created_at": row["created_at"],
        "paper_count": len(json.loads(row["papers_json"])),
        "strategy": json.loads(row["strategy_json"]),
        "report": row["report"],
    } for row in rows]


def get_session(session_id: str, owner_id: str) -> dict | None:
    with _connect() as connection:
        row = connection.execute(
            "SELECT id, question, created_at, papers_json, strategy_json, report "
            "FROM research_sessions WHERE id = ? AND owner_id = ?",
            (session_id, owner_id),
        ).fetchone()
    if row is None:
        return None
    return {
        "id": row["id"],
        "question": row["question"],
        "created_at": row["created_at"],
        "papers": json.loads(row["papers_json"]),
        "strategy": json.loads(row["strategy_json"]),
        "report": row["report"],
    }


def save_report(session_id: str, report: str, owner_id: str) -> bool:
    with _connect() as connection:
        cursor = connection.execute(
            "UPDATE research_sessions SET report = ? WHERE id = ? AND owner_id = ?",
            (report, session_id, owner_id),
        )
    return cursor.rowcount > 0


def delete_session(session_id: str, owner_id: str) -> bool:
    with _connect() as connection:
        cursor = connection.execute(
            "DELETE FROM research_sessions WHERE id = ? AND owner_id = ?",
            (session_id, owner_id),
        )
    return cursor.rowcount > 0
