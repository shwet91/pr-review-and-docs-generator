from sqlalchemy import ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from backend.db.base import Base


class PullRequestReview(Base):
    __tablename__ = "pull_request_reviews"
    __table_args__ = (UniqueConstraint("project_id", "number", "head_sha"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    project_id: Mapped[int] = mapped_column(ForeignKey("projects.id"))
    number: Mapped[int]
    head_sha: Mapped[str]
    verdict: Mapped[str]
    summary: Mapped[str]
