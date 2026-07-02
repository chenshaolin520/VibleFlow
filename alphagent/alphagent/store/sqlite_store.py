from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any


class SQLiteStore:
    def __init__(self, db_path: Path | str | None = None):
        if db_path is None:
            db_path = Path.cwd() / "alphagent.db"
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS conversations (
                    conversation_id TEXT PRIMARY KEY,
                    data TEXT NOT NULL,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

    def save(self, conversation_id: str, data: dict[str, Any]) -> None:
        existing = self.load(conversation_id)
        existing.update(data)
        payload = json.dumps(existing, ensure_ascii=False)

        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO conversations (conversation_id, data, updated_at)
                VALUES (?, ?, CURRENT_TIMESTAMP)
                ON CONFLICT(conversation_id) DO UPDATE SET
                    data = excluded.data,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (conversation_id, payload),
            )

    def load(self, conversation_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT data FROM conversations WHERE conversation_id = ?",
                (conversation_id,),
            ).fetchone()

        if not row:
            return {}

        return json.loads(row["data"])

    def delete(self, conversation_id: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "DELETE FROM conversations WHERE conversation_id = ?",
                (conversation_id,),
            )

    def list_conversations(self) -> list[str]:
        with self._connect() as conn:
            rows = conn.execute(
                "SELECT conversation_id FROM conversations ORDER BY updated_at DESC"
            ).fetchall()
        return [row["conversation_id"] for row in rows]

    def get_conversation_count(self) -> int:
        with self._connect() as conn:
            row = conn.execute("SELECT COUNT(*) AS count FROM conversations").fetchone()
        return int(row["count"])
