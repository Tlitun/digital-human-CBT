from __future__ import annotations

from app.agents.base import StructuredAgent
from app.models.domain import (
    AgentContext,
    AgentName,
    AgentResult,
    AgentTask,
    ArtifactType,
    BlackboardArtifact,
)
from app.models.prompts import PromptRegistry


def _latest_payload(ctx: AgentContext, artifact_type: str) -> dict:
    artifacts = ctx.blackboard_view.get("artifacts", [])
    for artifact in reversed(artifacts):
        if artifact.get("artifact_type") == artifact_type:
            return artifact.get("payload", {})
    return {}


class IssueAgent(StructuredAgent):
    def __init__(self, prompt_registry: PromptRegistry, model_adapter=None) -> None:
        super().__init__(
            name=AgentName.AISSUE,
            prompt_key="aissue",
            prompt_registry=prompt_registry,
            model_adapter=model_adapter,
        )

    def result_from_json(self, task: AgentTask, ctx: AgentContext, data: dict) -> AgentResult:
        issue_model = {
            "event": str(data.get("event", ctx.parsed_input.summary)),
            "automatic_thought": str(data.get("automatic_thought", "Something bad will happen.")),
            "emotion": str(data.get("emotion", ",".join(ctx.parsed_input.emotion_cues or ["stress"]))),
            "behavior": str(data.get("behavior", "avoidance")),
        }
        return AgentResult(
            artifact=BlackboardArtifact(
                artifact_type=ArtifactType.ISSUE_MODEL,
                producer=self.name,
                payload=issue_model,
            ),
            summary=str(data.get("summary", "Issue model created.")),
            handoff_to=AgentName.ACOG,
        )

    def fallback(self, task: AgentTask, ctx: AgentContext) -> AgentResult:
        event = ctx.parsed_input.summary
        automatic_thought = "我可能撑不住，事情会继续失控。"
        if "study_stress" in ctx.parsed_input.topics:
            automatic_thought = "如果这次做不好，就说明我不够好。"
        elif "work_stress" in ctx.parsed_input.topics:
            automatic_thought = "我必须立刻把所有问题都解决，否则就会失败。"
        behavior = "反复担心、回避休息或拖延应对。"
        if "sleep" in ctx.parsed_input.topics:
            behavior = "睡前反复思考问题，导致入睡困难和第二天精力下降。"
        return AgentResult(
            artifact=BlackboardArtifact(
                artifact_type=ArtifactType.ISSUE_MODEL,
                producer=self.name,
                payload={
                    "event": event,
                    "automatic_thought": automatic_thought,
                    "emotion": ", ".join(ctx.parsed_input.emotion_cues or ["stress"]),
                    "behavior": behavior,
                },
            ),
            summary="Problem model linked event, thought, emotion, and behavior.",
            handoff_to=AgentName.ACOG,
        )


class CognitiveAgent(StructuredAgent):
    def __init__(self, prompt_registry: PromptRegistry, model_adapter=None) -> None:
        super().__init__(
            name=AgentName.ACOG,
            prompt_key="acog",
            prompt_registry=prompt_registry,
            model_adapter=model_adapter,
        )

    def result_from_json(self, task: AgentTask, ctx: AgentContext, data: dict) -> AgentResult:
        reframe = str(data.get("reframe", "A more balanced thought was identified."))
        return AgentResult(
            artifact=BlackboardArtifact(
                artifact_type=ArtifactType.COGNITIVE_REFRAME,
                producer=self.name,
                payload={"reframe": reframe},
            ),
            summary=str(data.get("summary", "Cognitive reframe completed.")),
            handoff_to=AgentName.AGOAL,
        )

    def fallback(self, task: AgentTask, ctx: AgentContext) -> AgentResult:
        issue_payload = _latest_payload(ctx, ArtifactType.ISSUE_MODEL.value)
        thought = issue_payload.get("automatic_thought", "事情会越来越糟。")
        reframe = (
            f"原先的想法是“{thought}”。更平衡的替代想法可以是："
            "虽然当前压力很大，但这不代表问题无法分步处理，我可以先完成一个最小可控步骤。"
        )
        return AgentResult(
            artifact=BlackboardArtifact(
                artifact_type=ArtifactType.COGNITIVE_REFRAME,
                producer=self.name,
                payload={"reframe": reframe},
            ),
            summary="Unhelpful thought challenged and reframed.",
            handoff_to=AgentName.AGOAL,
        )


class GoalAgent(StructuredAgent):
    def __init__(self, prompt_registry: PromptRegistry, model_adapter=None) -> None:
        super().__init__(
            name=AgentName.AGOAL,
            prompt_key="agoal",
            prompt_registry=prompt_registry,
            model_adapter=model_adapter,
        )

    def result_from_json(self, task: AgentTask, ctx: AgentContext, data: dict) -> AgentResult:
        goal = str(data.get("goal", "Set one SMART goal."))
        return AgentResult(
            artifact=BlackboardArtifact(
                artifact_type=ArtifactType.SMART_GOAL,
                producer=self.name,
                payload={"goal": goal},
            ),
            summary=str(data.get("summary", "SMART goal generated.")),
            handoff_to=AgentName.ABEHAV,
        )

    def fallback(self, task: AgentTask, ctx: AgentContext) -> AgentResult:
        issue_payload = _latest_payload(ctx, ArtifactType.ISSUE_MODEL.value)
        reframe_payload = _latest_payload(ctx, ArtifactType.COGNITIVE_REFRAME.value)
        base_goal = "在接下来 3 天内，每天安排 15 分钟梳理压力事件并记录一个更平衡的替代想法。"
        if "sleep" in ctx.parsed_input.topics:
            base_goal = (
                "在接下来 3 晚中，每晚固定一个上床时间，并在睡前 15 分钟停止工作/学习，"
                "改做一项放松活动。"
            )
        goal = (
            f"{base_goal} 当前目标与问题模型“{issue_payload.get('event', ctx.parsed_input.summary)}”"
            f"及认知调整结果“{reframe_payload.get('reframe', '')}”保持一致。"
        )
        return AgentResult(
            artifact=BlackboardArtifact(
                artifact_type=ArtifactType.SMART_GOAL,
                producer=self.name,
                payload={"goal": goal},
            ),
            summary="SMART goal aligned to the issue model and cognitive work.",
            handoff_to=AgentName.ABEHAV,
        )


class BehavioralActivationAgent(StructuredAgent):
    def __init__(self, prompt_registry: PromptRegistry, model_adapter=None) -> None:
        super().__init__(
            name=AgentName.ABEHAV,
            prompt_key="abehav",
            prompt_registry=prompt_registry,
            model_adapter=model_adapter,
        )

    def result_from_json(self, task: AgentTask, ctx: AgentContext, data: dict) -> AgentResult:
        plan = str(data.get("plan", "A behavioral plan was created."))
        return AgentResult(
            artifact=BlackboardArtifact(
                artifact_type=ArtifactType.BEHAVIOR_PLAN,
                producer=self.name,
                payload={"plan": plan},
            ),
            summary=str(data.get("summary", "Behavioral activation planned.")),
        )

    def fallback(self, task: AgentTask, ctx: AgentContext) -> AgentResult:
        goal_payload = _latest_payload(ctx, ArtifactType.SMART_GOAL.value)
        plan = (
            "行为激活计划：1. 今天先确定一个最小行动时段；"
            "2. 行动前写下最担心的自动化想法，并用新的平衡想法回应；"
            f"3. 完成后记录感受与结果。当前目标：{goal_payload.get('goal', '未设定')}。"
        )
        return AgentResult(
            artifact=BlackboardArtifact(
                artifact_type=ArtifactType.BEHAVIOR_PLAN,
                producer=self.name,
                payload={"plan": plan},
            ),
            summary="Behavioral activation plan completed.",
        )
