import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch

from alphagent.api.app import app
from alphagent.store.memory_store import MemoryStore


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def memory_store():
    store = MemoryStore()
    with patch("alphagent.api.app.store", store):
        yield store
