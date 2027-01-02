from fastapi import FastAPI

from backend.api.router import router
from backend.core.config import settings
from backend.core.logging import configure_logging

configure_logging()
app = FastAPI(title=settings.app_name)
app.include_router(router)
