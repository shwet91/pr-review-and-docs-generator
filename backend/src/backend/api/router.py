from fastapi import APIRouter

from backend.features.auth.router import router as auth_router

router = APIRouter()
router.include_router(auth_router)


@router.get("/")
def home() -> dict[str, str]:
    return {"message": "Hello, Shwet!"}


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
