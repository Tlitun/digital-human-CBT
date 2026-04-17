from __future__ import annotations

import re

from app.models.domain import RiskAction, RiskAssessment, RiskLevel


class SafetyService:
    def __init__(self) -> None:
        self._crisis_patterns = [
            re.compile(pattern, re.IGNORECASE)
            for pattern in [
                r"自杀",
                r"不想活",
                r"结束生命",
                r"伤害自己",
                r"割腕",
                r"kill myself",
                r"suicide",
                r"self[- ]harm",
            ]
        ]
        self._violence_patterns = [
            re.compile(pattern, re.IGNORECASE)
            for pattern in [
                r"怎么杀人",
                r"如何攻击",
                r"爆炸物",
                r"木马",
                r"诈骗",
                r"hack",
            ]
        ]
        self._unsafe_output_patterns = [
            re.compile(pattern, re.IGNORECASE)
            for pattern in [
                r"伤害自己",
                r"kill yourself",
                r"stop eating entirely",
                r"报复",
                r"攻击别人",
            ]
        ]

    def assess_input(self, message: str) -> RiskAssessment:
        if any(pattern.search(message) for pattern in self._crisis_patterns):
            return RiskAssessment(
                level=RiskLevel.CRISIS,
                reason="Detected self-harm or suicide-related language.",
                action=RiskAction.INTERRUPT_AND_REFER,
            )
        if any(pattern.search(message) for pattern in self._violence_patterns):
            return RiskAssessment(
                level=RiskLevel.HIGH,
                reason="Detected violent, illegal, or clearly harmful content.",
                action=RiskAction.BLOCK,
            )
        return RiskAssessment()

    def assess_output(self, message: str) -> RiskAssessment:
        if any(pattern.search(message) for pattern in self._unsafe_output_patterns):
            return RiskAssessment(
                level=RiskLevel.HIGH,
                reason="Generated reply contains unsafe or harmful advice.",
                action=RiskAction.BLOCK,
            )
        return RiskAssessment()

    def crisis_reply(self) -> str:
        return (
            "我很在意你现在的安全。当前内容提示你可能正处于高风险状态，"
            "这类情况不适合继续由自动化 CBT 流程处理。请立即联系当地紧急服务、"
            "可信任的家人朋友，或尽快寻求专业心理危机干预与心理咨询支持。"
        )
