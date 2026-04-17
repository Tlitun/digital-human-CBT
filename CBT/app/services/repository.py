from __future__ import annotations

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.config import Settings
from app.models.db import ArtifactRecord, Base, RiskEventRecord, SessionRecord, TurnRecord
from app.models.domain import BlackboardArtifact, RiskAssessment, RiskLevel, SessionSnapshot, SessionState


class DatabaseManager:
    def __init__(self, settings: Settings) -> None:
        self.engine = create_async_engine(settings.database_url, future=True)
        self.session_factory = async_sessionmaker(self.engine, expire_on_commit=False)

    async def create_all(self) -> None:
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def dispose(self) -> None:
        await self.engine.dispose()


class ChatRepository:
    def __init__(self, session_factory: async_sessionmaker[AsyncSession]) -> None:
        self.session_factory = session_factory

    async def get_or_create_session_state(self, session_id: str, user_id: str) -> SessionState:
        async with self.session_factory() as session:
            record = await session.get(SessionRecord, session_id)
            if record is None:
                record = SessionRecord(session_id=session_id, user_id=user_id)
                session.add(record)
                await session.commit()
                await session.refresh(record)
            return self._to_state(record)

    async def save_session_state(self, state: SessionState) -> None:
        async with self.session_factory() as session:
            record = await session.get(SessionRecord, state.session_id)
            if record is None:
                record = SessionRecord(session_id=state.session_id, user_id=state.user_id)
                session.add(record)
            self._apply_state(record, state)
            await session.commit()

    async def persist_turn(
        self,
        *,
        state: SessionState,
        user_message: str,
        assistant_reply: str,
        active_agents: list[str],
        phase_before: str,
        risk_assessment: RiskAssessment,
        artifacts: Sequence[BlackboardArtifact] = (),
    ) -> int:
        async with self.session_factory() as session:
            record = await session.get(SessionRecord, state.session_id)
            if record is None:
                record = SessionRecord(session_id=state.session_id, user_id=state.user_id)
                session.add(record)
            self._apply_state(record, state)
            turn = TurnRecord(
                session_id=state.session_id,
                user_message=user_message,
                assistant_reply=assistant_reply,
                active_agents=active_agents,
                risk_level=risk_assessment.level.value,
                phase_before=phase_before,
                phase_after=state.phase.value,
            )
            session.add(turn)
            await session.flush()
            if risk_assessment.level != RiskLevel.NONE:
                session.add(
                    RiskEventRecord(
                        session_id=state.session_id,
                        turn_id=turn.id,
                        risk_level=risk_assessment.level.value,
                        reason=risk_assessment.reason,
                        action=risk_assessment.action.value,
                    )
                )
            for artifact in artifacts:
                session.add(
                    ArtifactRecord(
                        session_id=state.session_id,
                        turn_id=turn.id,
                        artifact_type=artifact.artifact_type.value,
                        producer=artifact.producer.value,
                        payload=artifact.payload,
                    )
                )
            await session.commit()
            return int(turn.id)

    async def get_session_snapshot(self, session_id: str) -> SessionSnapshot | None:
        async with self.session_factory() as session:
            record = await session.get(SessionRecord, session_id)
            if record is None:
                return None
            state = self._to_state(record)
            return SessionSnapshot(**state.model_dump())

    async def count_rows(self, model) -> int:
        async with self.session_factory() as session:
            result = await session.execute(select(model))
            return len(result.scalars().all())

    def _to_state(self, record: SessionRecord) -> SessionState:
        return SessionState(
            session_id=record.session_id,
            user_id=record.user_id,
            phase=record.phase,
            substage=record.substage,
            mood_score=record.mood_score,
            agenda=record.agenda,
            trust_established=record.trust_established,
            current_issue_summary=record.current_issue_summary,
            last_cognitive_reframe=record.last_cognitive_reframe,
            current_goal=record.current_goal,
            behavior_plan=record.behavior_plan,
            latest_summary=record.latest_summary,
            risk_level=record.risk_level,
            created_at=record.created_at,
            updated_at=record.updated_at,
        )

    def _apply_state(self, record: SessionRecord, state: SessionState) -> None:
        record.user_id = state.user_id
        record.phase = state.phase.value
        record.substage = state.substage
        record.mood_score = state.mood_score
        record.agenda = state.agenda
        record.trust_established = state.trust_established
        record.current_issue_summary = state.current_issue_summary
        record.last_cognitive_reframe = state.last_cognitive_reframe
        record.current_goal = state.current_goal
        record.behavior_plan = state.behavior_plan
        record.latest_summary = state.latest_summary
        record.risk_level = state.risk_level.value
