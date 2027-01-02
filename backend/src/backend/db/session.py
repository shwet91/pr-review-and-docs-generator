from functools import cache

from sqlalchemy import URL, make_url
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.pool import NullPool

from backend.core.config import settings


def database_url() -> URL:
    if not settings.database_url:
        raise RuntimeError("Set DATABASE_URL to use the database.")
    url = make_url(settings.database_url)
    if url.drivername == "postgresql":
        return url.set(drivername="postgresql+asyncpg")
    return url


def create_engine() -> AsyncEngine:
    url = database_url()
    if url.host and url.host.endswith(".pooler.supabase.com") and url.port == 6543:
        return create_async_engine(
            url,
            poolclass=NullPool,
            connect_args={"ssl": "require", "statement_cache_size": 0},
        )
    return create_async_engine(url, pool_pre_ping=True)


@cache
def session_factory() -> async_sessionmaker[AsyncSession]:
    engine = create_engine()
    return async_sessionmaker(engine, expire_on_commit=False)
