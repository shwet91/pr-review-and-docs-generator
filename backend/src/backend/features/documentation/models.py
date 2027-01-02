from sqlalchemy import ForeignKey
from sqlalchemy.orm import Mapped, mapped_column

from backend.db.base import Base


class CommitDocument(Base):
    __tablename__ = "commit_documents"

    commit_id: Mapped[int] = mapped_column(ForeignKey("commits.id"), primary_key=True)
    content: Mapped[str]


class MasterDocument(Base):
    __tablename__ = "master_documents"

    branch_id: Mapped[int] = mapped_column(ForeignKey("branches.id"), primary_key=True)
    content: Mapped[str]
