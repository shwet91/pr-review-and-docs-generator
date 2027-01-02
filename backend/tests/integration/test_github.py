from unittest.mock import AsyncMock
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncSession

from backend.features.auth import github
from backend.features.auth.schemas import CurrentUser
from backend.main import app


@pytest.fixture
def github_db(monkeypatch):
    monkeypatch.setattr(github.settings, "github_client_id", "test-id")
    monkeypatch.setattr(github.settings, "github_client_secret", "test-secret")
    account = CurrentUser(
        id="account", name="Test", email="test@example.com", emailVerified=True
    )
    db = AsyncMock(spec=AsyncSession)
    app.dependency_overrides[github.get_current_user] = lambda: account
    app.dependency_overrides[github.get_db] = lambda: db
    yield db
    del app.dependency_overrides[github.get_current_user]
    del app.dependency_overrides[github.get_db]


def test_existing_installation_authorizes_and_syncs(
    client: TestClient, github_db, monkeypatch
):
    response = client.get("/auth/github/connect", follow_redirects=False)
    url = urlsplit(response.headers["location"])
    assert url.path == "/login/oauth/authorize"
    state = parse_qs(url.query)["state"][0]
    assert github_db.add.call_args.args[0].state == state
    github_db.scalar.return_value = state
    responses = {
        "/login/oauth/access_token": {"access_token": "test-token"},
        "/user": {"id": 12, "login": "tester"},
        "/user/installations": {"installations": [{"id": 17}]},
        "/user/installations/17/repositories": {
            "repositories": [
                {"id": 22, "full_name": "tester/sample", "default_branch": "dev"}
            ]
        },
    }

    async def respond(self, request, **kwargs):
        if request.url.host == "api.github.com":
            assert request.headers["authorization"] == "Bearer test-token"
        return httpx.Response(200, json=responses[request.url.path], request=request)

    monkeypatch.setattr(httpx.AsyncClient, "send", respond)
    save = AsyncMock(return_value=True)
    monkeypatch.setattr(github, "save_connection", save)
    response = client.get(
        "/auth/github/callback",
        params={"state": state, "code": "test"},
        follow_redirects=False,
    )
    assert response.headers["location"].endswith("/dashboard?github=connected")
    save.assert_awaited_once_with(
        github_db, "account", 12, "tester", {22: ("tester/sample", "dev", 17)}
    )


def test_missing_installation_starts_setup_once(
    client: TestClient, github_db, monkeypatch
):
    monkeypatch.setattr(github, "fetch_github", AsyncMock(return_value=None))
    github_db.scalar.return_value = "original"
    response = client.get(
        "/auth/github/callback?state=original&code=test", follow_redirects=False
    )
    url = urlsplit(response.headers["location"])
    assert url.path.endswith("/installations/new")
    state = parse_qs(url.query)["state"][0]
    assert state != "original"
    assert github_db.add.call_args.args[0].state == state
    github_db.scalar.return_value = state
    response = client.get(
        "/auth/github/callback",
        params={"state": state, "code": "second"},
        follow_redirects=False,
    )
    assert response.headers["location"].endswith("/dashboard?github=cancelled")
