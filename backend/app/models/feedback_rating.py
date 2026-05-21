import uuid
from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import Uuid

from app.models.base import Base, TimestampMixin, UUIDMixin


class FeedbackRating(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "feedback_ratings"

    review_comment_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("review_comments.id"), nullable=False)
    rater_id: Mapped[uuid.UUID] = mapped_column(Uuid, nullable=False)  # Maintainer contributor ID
    rating: Mapped[str] = mapped_column(String(20), nullable=False)  # useful, not_useful
    note: Mapped[str | None] = mapped_column(Text, nullable=True)

    review_comment = relationship("ReviewComment", back_populates="feedback_ratings")
