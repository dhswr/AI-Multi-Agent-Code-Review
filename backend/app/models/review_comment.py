import uuid
from sqlalchemy import Boolean, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import Uuid

from app.models.base import Base, TimestampMixin, UUIDMixin


class ReviewComment(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "review_comments"

    review_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("reviews.id"), nullable=False)
    agent_name: Mapped[str] = mapped_column(String(50), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)  # blocker, warning, suggestion
    file_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    line_start: Mapped[int | None] = mapped_column(Integer, nullable=True)
    line_end: Mapped[int | None] = mapped_column(Integer, nullable=True)
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    body: Mapped[str] = mapped_column(Text, nullable=False)
    technical_detail: Mapped[str | None] = mapped_column(Text, nullable=True)
    suggestion_code: Mapped[str | None] = mapped_column(Text, nullable=True)
    resolved: Mapped[bool] = mapped_column(Boolean, default=False)
    resolved_by: Mapped[uuid.UUID | None] = mapped_column(Uuid, nullable=True)
    posted_to_platform: Mapped[bool] = mapped_column(Boolean, default=False)
    platform_comment_id: Mapped[str | None] = mapped_column(String(100), nullable=True)

    review = relationship("Review", back_populates="comments")
    feedback_ratings = relationship("FeedbackRating", back_populates="review_comment", cascade="all, delete-orphan")
