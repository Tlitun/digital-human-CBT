from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Base(DeclarativeBase):
    pass


class SessionRecord(Base):
    __tablename__ = "sessions"

    session_id: Mapped[str] = mapped_column(String(128), primary_key=True)
    user_id: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    phase: Mapped[str] = mapped_column(String(32), nullable=False, default="INIT")
    substage: Mapped[str] = mapped_column(String(64), nullable=False, default="new_session")
    mood_score: Mapped[int | None] = mapped_column(Integer, nullable=True)
    agenda: Mapped[str | None] = mapped_column(Text, nullable=True)
    trust_established: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    current_issue_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    last_cognitive_reframe: Mapped[str | None] = mapped_column(Text, nullable=True)
    current_goal: Mapped[str | None] = mapped_column(Text, nullable=True)
    behavior_plan: Mapped[str | None] = mapped_column(Text, nullable=True)
    latest_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    risk_level: Mapped[str] = mapped_column(String(32), nullable=False, default="none")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False
    )

    turns: Mapped[list["TurnRecord"]] = relationship(back_populates="session", cascade="all, delete-orphan")
    artifacts: Mapped[list["ArtifactRecord"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )
    risk_events: Mapped[list["RiskEventRecord"]] = relationship(
        back_populates="session", cascade="all, delete-orphan"
    )


class TurnRecord(Base):
    __tablename__ = "turns"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("sessions.session_id"), nullable=False, index=True)
    user_message: Mapped[str] = mapped_column(Text, nullable=False)
    assistant_reply: Mapped[str] = mapped_column(Text, nullable=False)
    active_agents: Mapped[list[str]] = mapped_column(JSON, nullable=False, default=list)
    risk_level: Mapped[str] = mapped_column(String(32), nullable=False)
    phase_before: Mapped[str] = mapped_column(String(32), nullable=False)
    phase_after: Mapped[str] = mapped_column(String(32), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    session: Mapped["SessionRecord"] = relationship(back_populates="turns")
    artifacts: Mapped[list["ArtifactRecord"]] = relationship(back_populates="turn", cascade="all, delete-orphan")
    risk_events: Mapped[list["RiskEventRecord"]] = relationship(
        back_populates="turn", cascade="all, delete-orphan"
    )


class ArtifactRecord(Base):
    __tablename__ = "artifacts"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("sessions.session_id"), nullable=False, index=True)
    turn_id: Mapped[int | None] = mapped_column(ForeignKey("turns.id"), nullable=True, index=True)
    artifact_type: Mapped[str] = mapped_column(String(64), nullable=False)
    producer: Mapped[str] = mapped_column(String(64), nullable=False)
    payload: Mapped[dict] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    session: Mapped["SessionRecord"] = relationship(back_populates="artifacts")
    turn: Mapped["TurnRecord"] = relationship(back_populates="artifacts")


class RiskEventRecord(Base):
    __tablename__ = "risk_events"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("sessions.session_id"), nullable=False, index=True)
    turn_id: Mapped[int | None] = mapped_column(ForeignKey("turns.id"), nullable=True, index=True)
    risk_level: Mapped[str] = mapped_column(String(32), nullable=False)
    reason: Mapped[str] = mapped_column(Text, nullable=False)
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utc_now, nullable=False)

    session: Mapped["SessionRecord"] = relationship(back_populates="risk_events")
    turn: Mapped["TurnRecord"] = relationship(back_populates="risk_events")
