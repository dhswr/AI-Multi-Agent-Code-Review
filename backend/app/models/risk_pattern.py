import uuid
from sqlalchemy import ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import Uuid

from app.models.base import Base, TimestampMixin, UUIDMixin


class RiskPattern(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "risk_patterns"

    project_id: Mapped[uuid.UUID] = mapped_column(Uuid, ForeignKey("projects.id"), nullable=False)
    category: Mapped[str] = mapped_column(String(50), nullable=False)  # security, performance, style, architecture
    pattern_name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    code_signature: Mapped[str | None] = mapped_column(Text, nullable=True)
    severity: Mapped[str] = mapped_column(String(20), default="warning")
    example_bad: Mapped[str | None] = mapped_column(Text, nullable=True)
    example_good: Mapped[str | None] = mapped_column(Text, nullable=True)
    occurrence_count: Mapped[int] = mapped_column(Integer, default=0)

    project = relationship("Project", back_populates="risk_patterns")
