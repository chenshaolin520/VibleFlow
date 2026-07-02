import os
from unittest.mock import patch

from alphagent.store.factory import get_store
from alphagent.store.memory_store import MemoryStore
from alphagent.store.sqlite_store import SQLiteStore


class TestStoreFactory:
    def test_memory_store(self):
        with patch.dict(os.environ, {"ALPHAGENT_STORE": "memory"}, clear=False):
            store = get_store()
        assert isinstance(store, MemoryStore)

    def test_sqlite_store_default(self, tmp_path, monkeypatch):
        monkeypatch.delenv("ALPHAGENT_STORE", raising=False)
        monkeypatch.setenv("ALPHAGENT_DB_PATH", str(tmp_path / "custom.db"))
        store = get_store()
        assert isinstance(store, SQLiteStore)
