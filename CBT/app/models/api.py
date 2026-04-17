from typing import Any

from pydantic import BaseModel, Field

from app.models.domain import RiskLevel, SessionPhase, SessionSnapshot


class ChatTurnRequest(BaseModel):
    session_id: str
    user_id: str
    message: str = Field(min_length=1)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ChatTurnResponse(BaseModel):
    reply: str
    session_phase: SessionPhase
    risk_level: RiskLevel
    active_agents: list[str]
    next_action: str


class SessionResponse(BaseModel):
    session: SessionSnapshot
