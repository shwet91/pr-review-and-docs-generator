from fastapi import APIRouter

router = APIRouter()


@router.get("/")
def home() -> dict[str, str]:
    return {"message": "Hello, Shwet!"}


@router.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}
