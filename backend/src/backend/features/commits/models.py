from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from backend.db.base import Base


class Commit(Base):
    __tablename__ = "commits"
    __table_args__ = (UniqueConstraint("project_id", "sha"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"))
    sha: Mapped[str]
    message: Mapped[str]
    committed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))


class BranchCommit(Base):
    __tablename__ = "branch_commits"

    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"), primary_key=True)
    commit_id: Mapped[int] = mapped_column(ForeignKey("commits.id"), primary_key=True)
