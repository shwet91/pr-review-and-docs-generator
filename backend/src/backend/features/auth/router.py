from typing import Annotated

from fastapi import APIRouter, Depends, Response

from backend.api.dependencies import get_current_user
from backend.features.auth.schemas import CurrentUser

router = APIRouter(tags=["auth"])


@router.get("/me")
async def me(
    user: Annotated[CurrentUser, Depends(get_current_user)], response: Response
) -> CurrentUser:
    response.headers["Cache-Control"] = "private, no-store"
    return user
