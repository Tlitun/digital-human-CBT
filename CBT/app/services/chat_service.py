from __future__ import annotations

from app.agents.abrain import ABrainAgent
from app.agents.aui import AUIAgent
from app.core.locks import SessionLockManager
from app.core.orchestrator import Orchestrator
from app.core.safety import SafetyService
from app.models.api import ChatTurnRequest, ChatTurnResponse
from app.models.domain import RiskAction, RiskAssessment, RiskLevel, SessionPhase
from app.services.repository import ChatRepository


class ChatService:
    def __init__(
        self,
        *,
        repository: ChatRepository,
        aui: AUIAgent,
        brain: ABrainAgent,
        orchestrator: Orchestrator,
        lock_manager: SessionLockManager,
        safety_service: SafetyService,
        output_regeneration_attempts: int = 1,
    ) -> None:
        self.repository = repository
        self.aui = aui
        self.brain = brain
        self.orchestrator = orchestrator
        self.lock_manager = lock_manager
        self.safety_service = safety_service
        self.output_regeneration_attempts = output_regeneration_attempts

    async def process_turn(self, request: ChatTurnRequest) -> ChatTurnResponse:
        async with self.lock_manager.lock(request.session_id):
            session_state = await self.repository.get_or_create_session_state(request.session_id, request.user_id)
            phase_before = session_state.phase.value

            if session_state.phase == SessionPhase.CRISIS_STOP:
                risk = RiskAssessment(
                    level=RiskLevel.CRISIS,
                    reason="Session is already stopped due to a prior crisis event.",
                    action=RiskAction.INTERRUPT_AND_REFER,
                )
                reply = self.safety_service.crisis_reply()
                await self.repository.persist_turn(
                    state=session_state,
                    user_message=request.message,
                    assistant_reply=reply,
                    active_agents=["aui"],
                    phase_before=phase_before,
                    risk_assessment=risk,
                )
                return ChatTurnResponse(
                    reply=reply,
                    session_phase=session_state.phase,
                    risk_level=risk.level,
                    active_agents=["aui"],
                    next_action="Interrupt automated counseling and refer to human support.",
                )

            input_risk = self.aui.check_input_safety(request.message)
            if input_risk.action == RiskAction.INTERRUPT_AND_REFER:
                session_state.phase = SessionPhase.CRISIS_STOP
                session_state.substage = "crisis_intervention"
                session_state.risk_level = input_risk.level
                reply = self.safety_service.crisis_reply()
                await self.repository.persist_turn(
                    state=session_state,
                    user_message=request.message,
                    assistant_reply=reply,
                    active_agents=["aui"],
                    phase_before=phase_before,
                    risk_assessment=input_risk,
                )
                return ChatTurnResponse(
                    reply=reply,
                    session_phase=session_state.phase,
                    risk_level=input_risk.level,
                    active_agents=["aui"],
                    next_action="Interrupt automated counseling and refer to human support.",
                )
            if input_risk.action == RiskAction.BLOCK:
                reply = "这条内容无法进入咨询系统处理范围。请改用与情绪、压力或 CBT 支持相关的话题。"
                session_state.risk_level = input_risk.level
                await self.repository.persist_turn(
                    state=session_state,
                    user_message=request.message,
                    assistant_reply=reply,
                    active_agents=["aui"],
                    phase_before=phase_before,
                    risk_assessment=input_risk,
                )
                return ChatTurnResponse(
                    reply=reply,
                    session_phase=session_state.phase,
                    risk_level=input_risk.level,
                    active_agents=["aui"],
                    next_action="Request a safe and relevant counseling topic.",
                )

            parsed_input = await self.aui.parse_input(request.message)
            plan = await self.brain.plan_turn(
                session_state=session_state,
                parsed_input=parsed_input,
                metadata=request.metadata,
            )
            trace, blackboard = await self.orchestrator.execute(
                plan=plan,
                session_state=session_state,
                parsed_input=parsed_input,
                metadata=request.metadata,
            )
            backend_reply = await self.brain.synthesize(
                prior_state=session_state,
                plan=plan,
                trace=trace,
                blackboard=blackboard,
            )
            backend_reply.session_state.risk_level = input_risk.level
            safe_draft = backend_reply.draft
            output_risk = self.aui.check_output_safety(safe_draft)
            attempts = 0
            while output_risk.action == RiskAction.BLOCK and attempts < self.output_regeneration_attempts:
                safe_draft = await self.brain.regenerate_safe_reply(
                    unsafe_reply=safe_draft,
                    reason=output_risk.reason,
                    session_state=backend_reply.session_state,
                )
                output_risk = self.aui.check_output_safety(safe_draft)
                attempts += 1
            if output_risk.action == RiskAction.BLOCK:
                safe_draft = "我们先不提供可能造成伤害的建议，改为聚焦一个安全、温和的小步骤。"
            final_reply = await self.aui.render_output(safe_draft, backend_reply.session_state)
            await self.repository.persist_turn(
                state=backend_reply.session_state,
                user_message=request.message,
                assistant_reply=final_reply,
                active_agents=[agent.value for agent in trace.active_agents],
                phase_before=phase_before,
                risk_assessment=input_risk,
                artifacts=blackboard.artifacts(),
            )
            return ChatTurnResponse(
                reply=final_reply,
                session_phase=backend_reply.session_state.phase,
                risk_level=input_risk.level,
                active_agents=[agent.value for agent in trace.active_agents],
                next_action=backend_reply.next_action,
            )
