import asyncio
import base64
import json
import logging
import secrets
import time
from itertools import batched
from typing import Annotated
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.routing import APIRoute
from sqlalchemy import delete, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.api.dependencies import get_current_user, get_db
from backend.core.config import settings
from backend.features.auth.models import GithubState, User
from backend.features.auth.schemas import CurrentUser
from backend.features.projects.models import Project, ProjectMember


# A legacy callback may land directly on FastAPI without the browser session.
# Hand it to the configured frontend, which forwards the cookie for validation.
class GithubRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def handle(request: Request):
            try:
                return await handler(request)
            except HTTPException as exc:
                if (
                    exc.status_code != 401
                    or request.method != "GET"
                    or request.url.path.endswith("/status")
                ):
                    raise
                url = f"{origin}{request.url.path}"
                if request.url.path.endswith("/callback"):
                    url += f"?{request.url.query}"
                return RedirectResponse(
                    url,
                    headers={
                        "Referrer-Policy": "no-referrer",
                        "Cache-Control": "no-store",
                    },
                )

        return handle


logger = logging.getLogger(__name__)
router = APIRouter(prefix="/auth/github", tags=["github"], route_class=GithubRoute)
Account = Annotated[CurrentUser, Depends(get_current_user)]
Database = Annotated[AsyncSession, Depends(get_db)]
origin = settings.better_auth_url.rstrip("/")


@router.get("/status")
async def status(account: Account, db: Database):
    user = await db.scalar(select(User).where(User.account_id == account.id))
    if not user:
        return {"login": None, "repositories": []}
    projects = await db.scalars(
        select(Project)
        .join(ProjectMember)
        .where(
            ProjectMember.user_id == user.id, ProjectMember.installation_id.is_not(None)
        )
        .order_by(Project.full_name)
    )
    return {
        "login": user.login,
        "repositories": [
            {"name": project.full_name, "branch": project.default_branch}
            for project in projects
        ],
    }


async def uninstall_personal_app(github_id: int):
    if not settings.github_private_key_path:
        raise HTTPException(503, "GitHub App private key missing")

    def encode(data: bytes):
        return base64.urlsafe_b64encode(data).rstrip(b"=")

    now = int(time.time())
    claims = {"iss": settings.github_client_id, "iat": now - 60, "exp": now + 300}
    message = (
        encode(b'{"alg":"RS256","typ":"JWT"}')
        + b"."
        + encode(json.dumps(claims).encode())
    )
    signer = await asyncio.create_subprocess_exec(
        "openssl",
        "dgst",
        "-sha256",
        "-sign",
        settings.github_private_key_path,
        stdin=asyncio.subprocess.PIPE,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.DEVNULL,
    )
    signature, _ = await signer.communicate(message)
    if signer.returncode:
        raise HTTPException(503, "GitHub App signing failed")
    token = (message + b"." + encode(signature)).decode()
    async with httpx.AsyncClient(
        base_url="https://api.github.com",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
        },
        timeout=httpx.Timeout(15, connect=35),
    ) as client:
        page = 1
        while True:
            response = await client.get(
                "/app/installations", params={"per_page": 100, "page": page}
            )
            response.raise_for_status()
            for installation in response.json():
                if (
                    installation["target_type"] == "User"
                    and installation["target_id"] == github_id
                ):
                    installation_id = int(installation["id"])
                    result = await client.delete(
                        f"/app/installations/{installation_id}"
                    )
                    if result.status_code != 204:
                        raise HTTPException(502, "GitHub uninstall failed")
                    return
            if "next" not in response.links:
                return
            page += 1


@router.post("/disconnect")
async def disconnect(account: Account, db: Database, request: Request):
    if request.headers.get("origin") != origin:
        raise HTTPException(403, "Invalid origin")
    await db.execute(delete(GithubState).where(GithubState.account_id == account.id))
    user = await db.scalar(
        select(User).where(User.account_id == account.id).with_for_update()
    )
    if user:
        try:
            await uninstall_personal_app(user.github_id)
        except (httpx.HTTPError, OSError, ValueError, KeyError, TypeError) as exc:
            raise HTTPException(502, "GitHub uninstall failed") from exc
        await clear_installations(db, user)
        user.account_id = None
    await db.commit()
    return RedirectResponse(f"{origin}/dashboard", status_code=303)


async def new_state(account: Account, db: Database, *, installing: bool = False):
    now = int(time.time())
    state = secrets.token_urlsafe(32)
    if installing:
        state = f"install_{state}"
    await db.execute(delete(GithubState).where(GithubState.expires <= now))
    db.add(GithubState(state=state, account_id=account.id, expires=now + 900))
    await db.commit()
    return state


def authorize(state: str):
    params = urlencode({"client_id": settings.github_client_id, "state": state})
    return RedirectResponse(f"https://github.com/login/oauth/authorize?{params}")


@router.get("/connect")
async def connect(account: Account, db: Database):
    if not settings.github_client_id or not settings.github_client_secret:
        raise HTTPException(503, "GitHub credentials missing")
    return authorize(await new_state(account, db))


async def pages(client: httpx.AsyncClient, path: str, key: str):
    page = 1
    while True:
        response = await client.get(path, params={"per_page": 100, "page": page})
        response.raise_for_status()
        items = response.json()[key]
        if not isinstance(items, list):
            raise TypeError("Invalid GitHub response")
        for item in items:
            yield item
        if "next" not in response.links:
            break
        page += 1


class GithubAuthorizationError(Exception):
    pass


async def fetch_github(code: str):
    timeout = httpx.Timeout(15, connect=35)
    async with httpx.AsyncClient(
        transport=httpx.AsyncHTTPTransport(retries=1),
        timeout=timeout,
    ) as client:
        response = await client.post(
            "https://github.com/login/oauth/access_token",
            data={
                "client_id": settings.github_client_id,
                "client_secret": settings.github_client_secret,
                "code": code,
            },
            headers={"Accept": "application/json"},
        )
        response.raise_for_status()
        payload = response.json()
        if "error" in payload:
            raise GithubAuthorizationError(payload["error"])
        token = payload["access_token"]

    repos = {}
    async with httpx.AsyncClient(
        base_url="https://api.github.com",
        headers={
            "Authorization": f"Bearer {token}",
            "Accept": "application/vnd.github+json",
        },
        transport=httpx.AsyncHTTPTransport(retries=1),
        timeout=timeout,
    ) as client:
        response = await client.get("/user")
        response.raise_for_status()
        profile = response.json()
        installed = False
        async for installation in pages(client, "/user/installations", "installations"):
            installed = True
            if installation.get("suspended_at"):
                continue
            installation_id = int(installation["id"])
            path = f"/user/installations/{installation_id}/repositories"
            async for repo in pages(client, path, "repositories"):
                repos[int(repo["id"])] = (
                    repo["full_name"],
                    repo["default_branch"],
                    installation_id,
                )
    if not installed:
        return None
    return int(profile["id"]), profile["login"], repos


async def clear_installations(db: AsyncSession, user: User):
    await db.execute(
        delete(ProjectMember).where(
            ProjectMember.user_id == user.id, ProjectMember.installation_id.is_not(None)
        )
    )


async def save_connection(
    db: Database, account_id: str, github_id: int, login: str, repos: dict
):
    user = await db.scalar(
        select(User).where(User.github_id == github_id).with_for_update()
    )
    if user is None:
        user = User(github_id=github_id)
        db.add(user)
    elif user.account_id and user.account_id != account_id:
        return False
    user.account_id = account_id
    user.login = login
    await db.flush()
    await clear_installations(db, user)
    for batch in batched(sorted(repos.items()), 500):
        project = insert(Project).values(
            [
                {"github_id": repo_id, "full_name": name, "default_branch": branch}
                for repo_id, (name, branch, _) in batch
            ]
        )
        projects = await db.execute(
            project.on_conflict_do_update(
                index_elements=[Project.github_id],
                set_={
                    "full_name": project.excluded.full_name,
                    "default_branch": project.excluded.default_branch,
                },
            ).returning(Project.id, Project.github_id)
        )
        member = insert(ProjectMember).values(
            [
                {
                    "user_id": user.id,
                    "project_id": project_id,
                    "installation_id": repos[repo_id][2],
                }
                for project_id, repo_id in projects
            ]
        )
        await db.execute(
            member.on_conflict_do_update(
                index_elements=[ProjectMember.project_id, ProjectMember.user_id],
                set_={"installation_id": member.excluded.installation_id},
            )
        )
    await db.commit()
    return True


@router.get("/callback")
async def callback(
    account: Account,
    db: Database,
    state: str = "",
    code: str = "",
    error: str = "",
    installation_id: str = "",
):
    def finish(result: str):
        return RedirectResponse(f"{origin}/dashboard?github={result}", status_code=303)

    valid = await db.scalar(
        delete(GithubState)
        .where(
            GithubState.state == state,
            GithubState.account_id == account.id,
            GithubState.expires > int(time.time()),
        )
        .returning(GithubState.state)
    )
    if not valid:
        return finish("expired")
    if not code and installation_id and not error:
        await db.rollback()
        return authorize(state)
    await db.commit()
    if error or not code:
        return finish("cancelled")
    try:
        profile = await fetch_github(code)
        if profile is None:
            if state.startswith("install_"):
                return finish("cancelled")
            install_state = await new_state(account, db, installing=True)
            return RedirectResponse(
                f"https://github.com/apps/{settings.github_app_slug}/installations/new?state={install_state}"
            )
        if not await save_connection(db, account.id, *profile):
            return finish("conflict")
    except IntegrityError:
        await db.rollback()
        return finish("conflict")
    except GithubAuthorizationError as exc:
        if exc.args[0] == "redirect_uri_mismatch":
            return finish("callbackMismatch")
        if exc.args[0] == "incorrect_client_credentials":
            return finish("credentials")
        return finish("authorization")
    except httpx.RequestError as exc:
        logger.warning("GitHub request failed: %s", type(exc).__name__)
        return finish("network")
    except httpx.HTTPStatusError as exc:
        path = exc.request.url.path
        stage = path.rsplit("/", 1)[-1]
        status = exc.response.status_code
        logger.warning("GitHub %s returned HTTP %d", stage, status)
        return finish(f"{stage}_{status}")
    except KeyError as exc:
        logger.warning("Missing GitHub response field %s", exc.args[0])
        return finish(f"missing_{exc.args[0]}")
    except TypeError, ValueError:
        logger.warning("Invalid GitHub response format")
        return finish("invalidResponse")
    return finish("connected")
