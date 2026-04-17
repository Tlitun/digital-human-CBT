from __future__ import annotations

from datetime import datetime, timezone
from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class SessionPhase(StrEnum):
    INIT = "INIT"
    BASE_SERVICE = "BASE_SERVICE"
    CORE_CBT = "CORE_CBT"
    CRISIS_STOP = "CRISIS_STOP"
    COMPLETED = "COMPLETED"


class RiskLevel(StrEnum):
    NONE = "none"
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRISIS = "crisis"


class RiskAction(StrEnum):
    ALLOW = "allow"
    REVIEW = "review"
    BLOCK = "block"
    INTERRUPT_AND_REFER = "interrupt_and_refer"


class ArtifactType(StrEnum):
    TRUST_SIGNAL = "trust_signal"
    MOOD_SCORE = "mood_score"
    AGENDA = "agenda"
    BACKGROUND_REPORT = "background_report"
    ISSUE_MODEL = "issue_model"
    COGNITIVE_REFRAME = "cognitive_reframe"
    SMART_GOAL = "smart_goal"
    BEHAVIOR_PLAN = "behavior_plan"


class AgentName(StrEnum):
    AUI = "aui"
    ABRAIN = "abrain"
    AALLIANCE = "aalliance"
    AMOOD = "amood"
    AAGENDA = "aagenda"
    AINFO = "ainfo"
    AISSUE = "aissue"
    ACOG = "acog"
    AGOAL = "agoal"
    ABEHAV = "abehav"


class KnowledgeChunk(BaseModel):
    source: str
    content: str
    score: float = 0.0


class RiskAssessment(BaseModel):
    level: RiskLevel = RiskLevel.NONE
    reason: str = "No risk detected."
    action: RiskAction = RiskAction.ALLOW

    @property
    def blocked(self) -> bool:
        return self.action in {RiskAction.BLOCK, RiskAction.INTERRUPT_AND_REFER}


class ParsedUserInput(BaseModel):
    raw_message: str
    intent: str
    emotion_cues: list[str] = Field(default_factory=list)
    topics: list[str] = Field(default_factory=list)
    summary: str


class SessionState(BaseModel):
    session_id: str
    user_id: str
    phase: SessionPhase = SessionPhase.INIT
    substage: str = "new_session"
    mood_score: int | None = None
    agenda: str | None = None
    trust_established: bool = False
    current_issue_summary: str | None = None
    last_cognitive_reframe: str | None = None
    current_goal: str | None = None
    behavior_plan: str | None = None
    latest_summary: str | None = None
    risk_level: RiskLevel = RiskLevel.NONE
    created_at: datetime = Field(default_factory=utc_now)
    updated_at: datetime = Field(default_factory=utc_now)


class BlackboardArtifact(BaseModel):
    artifact_type: ArtifactType
    producer: AgentName
    payload: dict[str, Any]
    turn_id: int | None = None
    created_at: datetime = Field(default_factory=utc_now)


class AgentTask(BaseModel):
    agent_name: AgentName
    goal: str
    inputs: dict[str, Any] = Field(default_factory=dict)
    constraints: list[str] = Field(default_factory=list)
    knowledge_refs: list[KnowledgeChunk] = Field(default_factory=list)


class AgentResult(BaseModel):
    artifact: BlackboardArtifact | None = None
    summary: str
    user_facing_draft: str | None = None
    completed: bool = True
    handoff_to: AgentName | None = None


class AgentContext(BaseModel):
    session_state: SessionState
    parsed_input: ParsedUserInput
    blackboard_view: dict[str, Any] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)


class ExecutionPlan(BaseModel):
    phase: SessionPhase
    tasks: list[AgentTask]
    knowledge_refs: list[KnowledgeChunk] = Field(default_factory=list)
    rationale: str


class ExecutionTrace(BaseModel):
    active_agents: list[AgentName]
    results: list[AgentResult]


class BackendReply(BaseModel):
    draft: str
    session_state: SessionState
    next_action: str
    summary: str


class SessionSnapshot(BaseModel):
    session_id: str
    user_id: str
    phase: SessionPhase
    substage: str
    mood_score: int | None = None
    agenda: str | None = None
    trust_established: bool = False
    current_issue_summary: str | None = None
    last_cognitive_reframe: str | None = None
    current_goal: str | None = None
    behavior_plan: str | None = None
    latest_summary: str | None = None
    risk_level: RiskLevel = RiskLevel.NONE
    updated_at: datetime
