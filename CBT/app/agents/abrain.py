from __future__ import annotations

from collections.abc import Sequence

from app.core.blackboard import Blackboard
from app.core.state_machine import CBTStateMachine
from app.integrations.knowledge_gateway import KnowledgeGateway
from app.models.domain import (
    AgentName,
    AgentTask,
    ArtifactType,
    BackendReply,
    ExecutionPlan,
    ExecutionTrace,
    ParsedUserInput,
    SessionPhase,
    SessionState,
)


class ABrainAgent:
    def __init__(self, state_machine: CBTStateMachine, knowledge_gateway: KnowledgeGateway) -> None:
        self.state_machine = state_machine
        self.knowledge_gateway = knowledge_gateway

    async def plan_turn(
        self,
        *,
        session_state: SessionState,
        parsed_input: ParsedUserInput,
        metadata: dict,
    ) -> ExecutionPlan:
        phase = self.state_machine.next_phase_for_execution(session_state)
        if phase == SessionPhase.CRISIS_STOP:
            return ExecutionPlan(phase=phase, tasks=[], knowledge_refs=[], rationale="Crisis flow is interrupted.")
        knowledge_refs = await self.knowledge_gateway.retrieve(
            query=f"{parsed_input.summary} {' '.join(parsed_input.topics)}",
            max_results=3,
        )
        tasks = [
            AgentTask(
                agent_name=agent_name,
                goal=self._goal_for(agent_name),
                inputs={
                    "user_summary": parsed_input.summary,
                    "topics": parsed_input.topics,
                    "emotion_cues": parsed_input.emotion_cues,
                    "metadata": metadata,
                },
                constraints=[
                    "Only use blackboard artifacts for cross-agent information exchange.",
                    "Keep the output structured and brief.",
                ],
                knowledge_refs=knowledge_refs,
            )
            for agent_name in self.state_machine.chain_for_state(session_state)
        ]
        rationale = (
            "Base-service chain selected to establish alliance, mood, agenda, and background."
            if phase == SessionPhase.BASE_SERVICE
            else "Core CBT chain selected to analyze issue, reframe cognition, set goals, and activate behavior."
        )
        return ExecutionPlan(phase=phase, tasks=tasks, knowledge_refs=knowledge_refs, rationale=rationale)

    async def synthesize(
        self,
        *,
        prior_state: SessionState,
        plan: ExecutionPlan,
        trace: ExecutionTrace,
        blackboard: Blackboard,
    ) -> BackendReply:
        updated_state = prior_state.model_copy(deep=True)
        if plan.phase == SessionPhase.BASE_SERVICE and updated_state.phase == SessionPhase.INIT:
            updated_state.phase = SessionPhase.BASE_SERVICE
        for artifact in blackboard.artifacts():
            payload = artifact.payload
            if artifact.artifact_type == ArtifactType.TRUST_SIGNAL:
                updated_state.trust_established = bool(payload.get("trust_established", True))
            elif artifact.artifact_type == ArtifactType.MOOD_SCORE:
                updated_state.mood_score = int(payload.get("score"))
            elif artifact.artifact_type == ArtifactType.AGENDA:
                updated_state.agenda = str(payload.get("agenda"))
            elif artifact.artifact_type == ArtifactType.BACKGROUND_REPORT:
                updated_state.latest_summary = str(payload.get("report"))
            elif artifact.artifact_type == ArtifactType.ISSUE_MODEL:
                updated_state.current_issue_summary = self._issue_summary(payload)
            elif artifact.artifact_type == ArtifactType.COGNITIVE_REFRAME:
                updated_state.last_cognitive_reframe = str(payload.get("reframe"))
            elif artifact.artifact_type == ArtifactType.SMART_GOAL:
                updated_state.current_goal = str(payload.get("goal"))
            elif artifact.artifact_type == ArtifactType.BEHAVIOR_PLAN:
                updated_state.behavior_plan = str(payload.get("plan"))
                updated_state.latest_summary = str(payload.get("plan"))
        updated_state = self.state_machine.advance_after_execution(updated_state)
        summary = " | ".join(result.summary for result in trace.results if result.summary)
        draft = self._draft_reply(updated_state, plan.knowledge_refs)
        next_action = self._next_action(updated_state)
        return BackendReply(
            draft=draft,
            session_state=updated_state,
            next_action=next_action,
            summary=summary,
        )

    async def regenerate_safe_reply(self, unsafe_reply: str, reason: str, session_state: SessionState) -> str:
        if session_state.phase == SessionPhase.CRISIS_STOP:
            return "目前先不继续 CBT 分析，请优先联系身边可信任的人和专业危机支持。"
        return (
            "我会把建议调整得更安全一些。"
            "我们先聚焦当下最需要被理解的一件事，并把下一步限制在一个温和、可执行的小行动上。"
        )

    def _goal_for(self, agent_name: AgentName) -> str:
        goals = {
            AgentName.AALLIANCE: "Establish trust and confirm willingness to continue.",
            AgentName.AMOOD: "Assess current mood on a 0-10 scale.",
            AgentName.AAGENDA: "Set a focused agenda for this counseling turn.",
            AgentName.AINFO: "Gather background relevant to current stress and functioning.",
            AgentName.AISSUE: "Generate an issue conceptualization model.",
            AgentName.ACOG: "Identify and challenge unhelpful automatic thoughts.",
            AgentName.AGOAL: "Create a SMART goal based on the issue model and reframe.",
            AgentName.ABEHAV: "Create a behavioral activation plan connected to the SMART goal.",
        }
        return goals[agent_name]

    def _issue_summary(self, payload: dict) -> str:
        return (
            f"事件：{payload.get('event', '')}；"
            f"自动化想法：{payload.get('automatic_thought', '')}；"
            f"情绪：{payload.get('emotion', '')}；"
            f"行为：{payload.get('behavior', '')}"
        )

    def _draft_reply(self, state: SessionState, knowledge_refs: Sequence) -> str:
        evidence_text = ""
        if knowledge_refs:
            evidence_text = f" 参考 CBT 证据：{knowledge_refs[0].content[:90]}。"
        if state.phase == SessionPhase.CORE_CBT and state.behavior_plan:
            return (
                f"我们已经梳理出当前问题模式：{state.current_issue_summary or '已建立问题概念模型'}。"
                f"新的平衡想法是：{state.last_cognitive_reframe or '已完成认知调整'}。"
                f"接下来可以把目标定为：{state.current_goal or '已生成 SMART 目标'}。"
                f"{state.behavior_plan}{evidence_text}"
            )
        return (
            f"这轮我们先完成了基础框架建立。"
            f"当前心境约为 {state.mood_score if state.mood_score is not None else '未知'}/10，"
            f"会谈焦点是：{state.agenda or '待进一步明确'}。"
            f"背景整理如下：{state.latest_summary or '已收集基础信息'}。"
            "下一轮可以进入 CBT 核心分析。"
            f"{evidence_text}"
        )

    def _next_action(self, state: SessionState) -> str:
        if state.phase == SessionPhase.CORE_CBT and state.behavior_plan:
            return "Invite the user to try the behavior plan and report back."
        if state.phase == SessionPhase.CORE_CBT:
            return "Continue with core CBT exploration."
        if state.phase == SessionPhase.CRISIS_STOP:
            return "Interrupt automated counseling and refer to human support."
        return "Complete base-service framing."
