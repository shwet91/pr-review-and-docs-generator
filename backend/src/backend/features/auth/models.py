from sqlalchemy import BigInteger
from sqlalchemy.orm import Mapped, mapped_column

from backend.db.base import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    github_id: Mapped[int] = mapped_column(BigInteger, unique=True)
    login: Mapped[str]
    account_id: Mapped[str | None] = mapped_column(unique=True)


class GithubState(Base):
    __tablename__ = "github_states"

    state: Mapped[str] = mapped_column(primary_key=True)
    account_id: Mapped[str]
    expires: Mapped[int] = mapped_column(BigInteger)
