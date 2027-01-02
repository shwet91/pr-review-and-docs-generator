from collections.abc import AsyncIterator

import httpx
from fastapi import HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from backend.core.config import settings
from backend.db.session import session_factory
from backend.features.auth.schemas import CurrentUser


async def get_db() -> AsyncIterator[AsyncSession]:
    async with session_factory()() as session:
        yield session


async def get_current_user(request: Request) -> CurrentUser:
    """Ask Better Auth to verify the signed cookie and look up the live session."""
    origin = settings.better_auth_url.rstrip("/")
    cookie_name = "better-auth.session_token"
    if origin.startswith("https://"):
        cookie_name = f"__Secure-{cookie_name}"

    token = request.cookies.get(cookie_name)
    if not token or not token.isascii() or any(char in token for char in ";\r\n"):
        raise HTTPException(status_code=401, detail="Sign in required")

    try:
        async with httpx.AsyncClient(timeout=8, follow_redirects=False) as client:
            result = await client.get(
                f"{origin}/api/auth/get-session",
                params={"disableRefresh": "true", "disableCookieCache": "true"},
                headers={"Cookie": f"{cookie_name}={token}"},
            )
            result.raise_for_status()
            session = result.json()
        if session is None:
            raise HTTPException(status_code=401, detail="Session expired or invalid")
        return CurrentUser.model_validate(session["user"])
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
        raise HTTPException(
            status_code=503, detail="Session service unavailable"
        ) from exc
