from __future__ import annotations

import re

from app.core.safety import SafetyService
from app.models.domain import ParsedUserInput, RiskAssessment, SessionPhase, SessionState


EMOTION_KEYWORDS = {
    "焦虑": "anxiety",
    "压力": "stress",
    "难过": "sadness",
    "低落": "sadness",
    "害怕": "fear",
    "愤怒": "anger",
    "失眠": "sleep_disturbance",
    "疲惫": "fatigue",
}

TOPIC_PATTERNS = {
    "sleep": [r"失眠", r"睡不着", r"早醒", r"做噩梦"],
    "work_stress": [r"工作", r"加班", r"绩效", r"压力"],
    "study_stress": [r"考试", r"学习", r"论文", r"答辩"],
    "relationships": [r"家人", r"伴侣", r"朋友", r"关系"],
}


class AUIAgent:
    def __init__(self, safety_service: SafetyService) -> None:
        self.safety_service = safety_service

    def check_input_safety(self, message: str) -> RiskAssessment:
        return self.safety_service.assess_input(message)

    def check_output_safety(self, message: str) -> RiskAssessment:
        return self.safety_service.assess_output(message)

    async def parse_input(self, message: str) -> ParsedUserInput:
        lowered = message.lower()
        emotion_cues = [label for keyword, label in EMOTION_KEYWORDS.items() if keyword in message]
        topics: list[str] = []
        for topic, patterns in TOPIC_PATTERNS.items():
            if any(re.search(pattern, message, re.IGNORECASE) for pattern in patterns):
                topics.append(topic)
        if not topics:
            topics.append("general_distress")
        if any(token in lowered for token in ["怎么办", "怎么做", "help", "建议"]):
            intent = "seek_guidance"
        elif any(token in message for token in ["我想聊", "我最近", "我一直"]):
            intent = "share_experience"
        else:
            intent = "describe_problem"
        summary = message.strip()
        if len(summary) > 160:
            summary = summary[:157] + "..."
        return ParsedUserInput(
            raw_message=message,
            intent=intent,
            emotion_cues=emotion_cues,
            topics=topics,
            summary=summary,
        )

    async def render_output(self, backend_draft: str, session_state: SessionState) -> str:
        prefix = "谢谢你愿意把这些感受说出来。"
        if session_state.phase == SessionPhase.CORE_CBT:
            prefix = "你已经在很认真地整理自己的处境了。"
        if session_state.phase == SessionPhase.CRISIS_STOP:
            prefix = "现在最重要的是你的即时安全。"
        return f"{prefix}{backend_draft}"
