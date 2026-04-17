from __future__ import annotations

import re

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


class AllianceAgent(StructuredAgent):
    def __init__(self, prompt_registry: PromptRegistry, model_adapter=None) -> None:
        super().__init__(
            name=AgentName.AALLIANCE,
            prompt_key="aalliance",
            prompt_registry=prompt_registry,
            model_adapter=model_adapter,
        )

    def result_from_json(self, task: AgentTask, ctx: AgentContext, data: dict) -> AgentResult:
        trust = bool(data.get("trust_established", True))
        summary = str(data.get("summary", "Established a collaborative counseling stance."))
        return AgentResult(
            artifact=BlackboardArtifact(
                artifact_type=ArtifactType.TRUST_SIGNAL,
                producer=self.name,
                payload={
                    "trust_established": trust,
                    "user_ready": bool(data.get("user_ready", True)),
                    "statement": str(data.get("statement", "The user was welcomed into the process.")),
                },
            ),
            summary=summary,
            handoff_to=AgentName.AMOOD,
        )

    def fallback(self, task: AgentTask, ctx: AgentContext) -> AgentResult:
        statement = "已建立合作框架，向用户说明这是一个循序渐进、可随时调整的 CBT 支持过程。"
        return AgentResult(
            artifact=BlackboardArtifact(
                artifact_type=ArtifactType.TRUST_SIGNAL,
                producer=self.name,
                payload={
                    "trust_established": True,
                    "user_ready": True,
                    "statement": statement,
                },
            ),
            summary="Alliance established and expectations normalized.",
            handoff_to=AgentName.AMOOD,
        )


class MoodAgent(StructuredAgent):
    def __init__(self, prompt_registry: PromptRegistry, model_adapter=None) -> None:
        super().__init__(
            name=AgentName.AMOOD,
            prompt_key="amood",
            prompt_registry=prompt_registry,
            model_adapter=model_adapter,
        )

    def _infer_score(self, message: str) -> int:
        explicit = re.search(r"\b([0-9]|10)\b", message)
        if explicit:
            return max(0, min(10, int(explicit.group(1))))
        if any(token in message for token in ["崩溃", "绝望", "撑不住"]):
            return 2
        if any(token in message for token in ["焦虑", "压力", "失眠", "很累"]):
            return 4
        if any(token in message for token in ["烦", "忙", "担心"]):
            return 5
        return 6

    def result_from_json(self, task: AgentTask, ctx: AgentContext, data: dict) -> AgentResult:
        score = max(0, min(10, int(data.get("score", 5))))
        return AgentResult(
            artifact=BlackboardArtifact(
                artifact_type=ArtifactType.MOOD_SCORE,
                producer=self.name,
                payload={
                    "score": score,
                    "label": str(data.get("label", "Mood score captured.")),
                },
            ),
            summary=str(data.get("summary", "Mood score assessed.")),
            handoff_to=AgentName.AAGENDA,
        )

    def fallback(self, task: AgentTask, ctx: AgentContext) -> AgentResult:
        score = self._infer_score(ctx.parsed_input.raw_message)
        label = "目前情绪负荷偏高，需要先聚焦最紧迫的压力点。" if score <= 4 else "当前仍有一定可调节空间，可以继续探索。"
        return AgentResult(
            artifact=BlackboardArtifact(
                artifact_type=ArtifactType.MOOD_SCORE,
                producer=self.name,
                payload={"score": score, "label": label},
            ),
            summary=f"Mood checked at {score}/10.",
            handoff_to=AgentName.AAGENDA,
        )


class AgendaAgent(StructuredAgent):
    def __init__(self, prompt_registry: PromptRegistry, model_adapter=None) -> None:
        super().__init__(
            name=AgentName.AAGENDA,
            prompt_key="aagenda",
            prompt_registry=prompt_registry,
            model_adapter=model_adapter,
        )

    def result_from_json(self, task: AgentTask, ctx: AgentContext, data: dict) -> AgentResult:
        agenda = str(data.get("agenda", "Clarify the main stressor for today."))
        return AgentResult(
            artifact=BlackboardArtifact(
                artifact_type=ArtifactType.AGENDA,
                producer=self.name,
                payload={"agenda": agenda},
            ),
            summary=str(data.get("summary", "Agenda set.")),
            handoff_to=AgentName.AINFO,
        )

    def fallback(self, task: AgentTask, ctx: AgentContext) -> AgentResult:
        mood_payload = _latest_payload(ctx, ArtifactType.MOOD_SCORE.value)
        score = mood_payload.get("score")
        if "sleep" in ctx.parsed_input.topics:
            agenda = "聚焦近期压力与失眠之间的联系，并明确本次会谈最想缓解的一项困扰。"
        elif score is not None and score <= 4:
            agenda = "优先聚焦当前压垮感最明显的情境，缩小本轮讨论范围。"
        else:
            agenda = "明确本轮最重要的压力源，并为后续 CBT 探索建立焦点。"
        return AgentResult(
            artifact=BlackboardArtifact(
                artifact_type=ArtifactType.AGENDA,
                producer=self.name,
                payload={"agenda": agenda},
            ),
            summary="Agenda aligned to the strongest current concern.",
            handoff_to=AgentName.AINFO,
        )


class InfoAgent(StructuredAgent):
    def __init__(self, prompt_registry: PromptRegistry, model_adapter=None) -> None:
        super().__init__(
            name=AgentName.AINFO,
            prompt_key="ainfo",
            prompt_registry=prompt_registry,
            model_adapter=model_adapter,
        )

    def result_from_json(self, task: AgentTask, ctx: AgentContext, data: dict) -> AgentResult:
        report = str(data.get("report", "Background information collected."))
        return AgentResult(
            artifact=BlackboardArtifact(
                artifact_type=ArtifactType.BACKGROUND_REPORT,
                producer=self.name,
                payload={"report": report},
            ),
            summary=str(data.get("summary", "Background report generated.")),
        )

    def fallback(self, task: AgentTask, ctx: AgentContext) -> AgentResult:
        mood_payload = _latest_payload(ctx, ArtifactType.MOOD_SCORE.value)
        agenda_payload = _latest_payload(ctx, ArtifactType.AGENDA.value)
        sleep_flag = any(topic == "sleep" for topic in ctx.parsed_input.topics)
        report = (
            f"本轮聚焦议程：{agenda_payload.get('agenda', '未明确')}；"
            f"当前主观心境约 {mood_payload.get('score', '未知')}/10；"
            f"用户主要呈现 {', '.join(ctx.parsed_input.emotion_cues or ['stress'])}；"
            f"背景提示包含压力来源探索，"
            f"{'伴随失眠或睡眠受扰。' if sleep_flag else '需继续确认压力事件出现的频率与影响范围。'}"
        )
        return AgentResult(
            artifact=BlackboardArtifact(
                artifact_type=ArtifactType.BACKGROUND_REPORT,
                producer=self.name,
                payload={"report": report},
            ),
            summary="Background information consolidated for the CBT core stage.",
        )
