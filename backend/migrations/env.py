import asyncio

from alembic import context
from sqlalchemy import Connection

from backend.core.config import settings
from backend.db.base import Base
from backend.db.session import create_engine, database_url
from backend.features.auth import models as auth_models  # noqa: F401
from backend.features.branches import models as branches_models  # noqa: F401
from backend.features.commits import models as commits_models  # noqa: F401
from backend.features.documentation import models as documentation_models  # noqa: F401
from backend.features.projects import models as projects_models  # noqa: F401
from backend.features.reviews import models as reviews_models  # noqa: F401


def migrate(connection: Connection) -> None:
    context.configure(connection=connection, target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()


async def migrate_online() -> None:
    engine = create_engine()
    try:
        async with engine.connect() as connection:
            await connection.run_sync(migrate)
    finally:
        await engine.dispose()


if not settings.database_url:
    raise RuntimeError("Set DATABASE_URL before running migrations.")

if context.is_offline_mode():
    context.configure(url=database_url(), target_metadata=Base.metadata)
    with context.begin_transaction():
        context.run_migrations()
else:
    asyncio.run(migrate_online())
