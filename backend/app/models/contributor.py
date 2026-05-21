from datetime import datetime
import uuid
from sqlalchemy import DateTime, Float, ForeignKey, Integer, JSON, String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import Uuid

from app.models.base import Base, TimestampMixin, UUIDMixin


class Contributor(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "contributors"

    project_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("projects.id"), nullable=False)
    platform_user_id: Mapped[str] = mapped_column(String(100), nullable=False)
    username: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    trust_level: Mapped[str] = mapped_column(String(20), default="newcomer")  # newcomer, active, core
    preferred_language: Mapped[str] = mapped_column(String(10), default="en")
    total_prs: Mapped[int] = mapped_column(Integer, default=0)
    merged_prs: Mapped[int] = mapped_column(Integer, default=0)
    avg_review_rounds: Mapped[float] = mapped_column(Float, default=0.0)
    common_issues: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    first_contribution_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_contribution_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    project = relationship("Project", back_populates="contributors")
    pull_requests = relationship("PullRequest", back_populates="author")
