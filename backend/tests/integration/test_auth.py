import httpx
import pytest
from fastapi.testclient import TestClient

from backend.core.config import settings


def test_me_requires_session(client: TestClient) -> None:
    response = client.get("/me", headers={"X-User-Id": "unverified"})
    assert response.status_code == 401


def test_me_checks_live_session(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "better_auth_url", "https://app.example.com")
    cookie = "__Secure-better-auth.session_token=signed"
    user = {
        "id": "u1",
        "name": "Test",
        "email": "test@example.com",
        "emailVerified": False,
    }
    session = {"user": user, "session": {"token": "private"}}

    async def lookup(self, url, *, headers, params):
        assert url == "https://app.example.com/api/auth/get-session"
        assert headers == {"Cookie": cookie}
        assert params["disableCookieCache"] == "true"
        if session is None:
            return httpx.Response(200, content=b"null", request=httpx.Request("GET", url))
        return httpx.Response(200, json=session, request=httpx.Request("GET", url))

    monkeypatch.setattr(httpx.AsyncClient, "get", lookup)
    headers = {"Cookie": f"{cookie}; unrelated=private"}
    response = client.get("/me", headers=headers)
    assert response.status_code == 200
    assert response.json() == user
    assert "no-store" in response.headers["cache-control"]

    session = None
    assert client.get("/me", headers=headers).status_code == 401


def test_me_fails_closed_on_auth_outage(
    client: TestClient, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(settings, "better_auth_url", "http://localhost:3000")

    async def unavailable(self, *args, **kwargs):
        raise httpx.ConnectError("Unavailable")

    monkeypatch.setattr(httpx.AsyncClient, "get", unavailable)
    response = client.get("/me", headers={"Cookie": "better-auth.session_token=signed"})
    assert response.status_code == 503
