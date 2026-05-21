from datetime import datetime
import uuid
from sqlalchemy import Boolean, DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.types import Uuid

from app.models.base import Base, TimestampMixin, UUIDMixin


class Project(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "projects"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    platform: Mapped[str] = mapped_column(String(20), nullable=False)  # github, gitlab, gitee
    repo_url: Mapped[str] = mapped_column(String(512), nullable=False, unique=True)
    webhook_secret: Mapped[str] = mapped_column(String(512), nullable=False)
    platform_token_enc: Mapped[str] = mapped_column(Text, nullable=False)
    config_path: Mapped[str] = mapped_column(String(255), default=".ai-review.yml")
    config_content: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    last_indexed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    active: Mapped[bool] = mapped_column(Boolean, default=True)

    contributors = relationship("Contributor", back_populates="project", cascade="all, delete-orphan")
    pull_requests = relationship("PullRequest", back_populates="project", cascade="all, delete-orphan")
    architecture_docs = relationship("ArchitectureDoc", back_populates="project", cascade="all, delete-orphan")
    risk_patterns = relationship("RiskPattern", back_populates="project", cascade="all, delete-orphan")
