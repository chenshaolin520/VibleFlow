from __future__ import annotations

import os
from typing import Any

import httpx


class AlphaAgentClient:
    def __init__(self, base_url: str | None = None, *, timeout: float = 120.0):
        self.base_url = (base_url or os.getenv("ALPHAGENT_API_URL", "http://127.0.0.1:8000")).rstrip("/")
        self.timeout = timeout

    def _request(self, method: str, path: str, **kwargs: Any) -> httpx.Response:
        with httpx.Client(base_url=self.base_url, timeout=self.timeout) as client:
            response = client.request(method, path, **kwargs)
            response.raise_for_status()
            return response

    def health(self) -> dict[str, Any]:
        return self._request("GET", "/api/health").json()

    def chat(
        self,
        conversation_id: str,
        user_message: str,
        *,
        model: str | None = None,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "conversation_id": conversation_id,
            "user_message": user_message,
        }
        if model:
            payload["model"] = model
        return self._request("POST", "/api/chat", json=payload).json()

    def validate(self, conversation_id: str) -> dict[str, Any]:
        return self._request("POST", "/api/validate", json={"conversation_id": conversation_id}).json()

    def get_conversation(self, conversation_id: str) -> dict[str, Any]:
        return self._request("GET", f"/api/conversation/{conversation_id}").json()

    def delete_conversation(self, conversation_id: str) -> dict[str, Any]:
        return self._request("DELETE", f"/api/conversation/{conversation_id}").json()
