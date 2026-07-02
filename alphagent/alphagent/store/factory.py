from __future__ import annotations

import os
from pathlib import Path

from alphagent.store.memory_store import MemoryStore
from alphagent.store.sqlite_store import SQLiteStore


def get_store():
    store_type = os.getenv("ALPHAGENT_STORE", "sqlite").lower()
    if store_type == "memory":
        return MemoryStore()

    db_path = os.getenv("ALPHAGENT_DB_PATH")
    if db_path:
        return SQLiteStore(Path(db_path))

    default_path = Path(__file__).resolve().parents[2] / "alphagent.db"
    return SQLiteStore(default_path)
