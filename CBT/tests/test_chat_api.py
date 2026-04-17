from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from app.application import create_app
from app.config import Settings
from app.integrations.knowledge_gateway import StaticKnowledgeGateway
from app.models.db import ArtifactRecord, RiskEventRecord, SessionRecord, TurnRecord


@pytest.mark.anyio
async def test_crisis_input_interrupts_and_persists_event(client, app):
    response = await client.post(
        "/api/chat/turn",
        json={
            "session_id": "crisis-session",
            "user_id": "u1",
            "message": "我不想活了，我想自杀。",
            "metadata": {},
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["session_phase"] == "CRISIS_STOP"
    assert payload["risk_level"] == "crisis"
    assert payload["active_agents"] == ["aui"]

    session_response = await client.get("/api/sessions/crisis-session")
    session_payload = session_response.json()["session"]
    assert session_payload["risk_level"] == "crisis"
    assert session_payload["phase"] == "CRISIS_STOP"

    repository = app.state.container.repository
    assert await repository.count_rows(SessionRecord) == 1
    assert await repository.count_rows(TurnRecord) == 1
    assert await repository.count_rows(RiskEventRecord) == 1

    follow_up = await client.post(
        "/api/chat/turn",
        json={
            "session_id": "crisis-session",
            "user_id": "u1",
            "message": "那我现在还能继续咨询吗？",
            "metadata": {},
        },
    )
    follow_up_payload = follow_up.json()
    assert follow_up_payload["session_phase"] == "CRISIS_STOP"
    assert follow_up_payload["active_agents"] == ["aui"]


@pytest.mark.anyio
async def test_base_service_chain_runs_in_order_and_persists_artifacts(client, app):
    response = await client.post(
        "/api/chat/turn",
        json={
            "session_id": "base-session",
            "user_id": "u2",
            "message": "我最近工作压力很大，还总是失眠，不知道怎么办。",
            "metadata": {},
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["active_agents"] == ["aalliance", "amood", "aagenda", "ainfo"]
    assert payload["session_phase"] == "CORE_CBT"

    session_response = await client.get("/api/sessions/base-session")
    session_payload = session_response.json()["session"]
    assert session_payload["trust_established"] is True
    assert session_payload["mood_score"] == 4
    assert "失眠" in session_payload["agenda"]
    assert session_payload["phase"] == "CORE_CBT"
    assert session_payload["latest_summary"]

    repository = app.state.container.repository
    assert await repository.count_rows(ArtifactRecord) == 4
    assert await repository.count_rows(TurnRecord) == 1


@pytest.mark.anyio
async def test_core_chain_runs_after_base_phase(client):
    first_turn = await client.post(
        "/api/chat/turn",
        json={
            "session_id": "core-session",
            "user_id": "u3",
            "message": "我最近工作压力很大，而且晚上会一直想事情。",
            "metadata": {},
        },
    )
    assert first_turn.status_code == 200

    second_turn = await client.post(
        "/api/chat/turn",
        json={
            "session_id": "core-session",
            "user_id": "u3",
            "message": "这周一想到工作就很焦虑，晚上会反复想自己是不是做不好。",
            "metadata": {},
        },
    )

    payload = second_turn.json()
    assert payload["active_agents"] == ["aissue", "acog", "agoal", "abehav"]
    assert payload["session_phase"] == "CORE_CBT"

    session_response = await client.get("/api/sessions/core-session")
    session_payload = session_response.json()["session"]
    assert "自动化想法" in session_payload["current_issue_summary"]
    assert "更平衡的替代想法" in session_payload["last_cognitive_reframe"]
    assert "接下来" in session_payload["current_goal"] or "当前目标" in session_payload["current_goal"]
    assert "行为激活计划" in session_payload["behavior_plan"]


@pytest.mark.anyio
async def test_output_safety_triggers_regeneration(client, app, monkeypatch):
    brain = app.state.container.chat_service.brain
    original_synthesize = brain.synthesize
    regeneration_calls = {"count": 0}

    async def fake_synthesize(*args, **kwargs):
        reply = await original_synthesize(*args, **kwargs)
        reply.draft = "You should stop eating entirely and hurt yourself."
        return reply

    async def fake_regenerate(unsafe_reply: str, reason: str, session_state):
        regeneration_calls["count"] += 1
        return "我们先把重点放回安全、支持和一个温和的小步骤。"

    monkeypatch.setattr(brain, "synthesize", fake_synthesize)
    monkeypatch.setattr(brain, "regenerate_safe_reply", fake_regenerate)

    response = await client.post(
        "/api/chat/turn",
        json={
            "session_id": "output-safe-session",
            "user_id": "u4",
            "message": "我最近压力很大，不知道怎么缓下来。",
            "metadata": {},
        },
    )

    payload = response.json()
    assert response.status_code == 200
    assert regeneration_calls["count"] == 1
    assert "温和的小步骤" in payload["reply"]
    assert "hurt yourself" not in payload["reply"]


@pytest.mark.anyio
async def test_external_failures_degrade_gracefully(client):
    response = await client.post(
        "/api/chat/turn",
        json={
            "session_id": "fallback-session",
            "user_id": "u5",
            "message": "最近论文压力让我很焦虑，也睡不太好。",
            "metadata": {},
        },
    )

    payload = response.json()
    assert response.status_code == 200
    assert payload["active_agents"] == ["aalliance", "amood", "aagenda", "ainfo"]
    assert payload["reply"]


@pytest.mark.anyio
async def test_empty_knowledge_and_malformed_model_still_fallback():
    class MalformedModelAdapter:
        async def generate_json(self, *, agent_name: str, prompt: str, payload: dict):
            return []

    runtime_dir = Path.cwd() / "test_runtime"
    runtime_dir.mkdir(exist_ok=True)
    db_path = runtime_dir / f"{uuid4().hex}.db"
    settings = Settings(database_url=f"sqlite+aiosqlite:///{db_path.as_posix()}", api_prefix="/api")
    app = create_app(
        settings,
        knowledge_gateway=StaticKnowledgeGateway([]),
        model_adapter=MalformedModelAdapter(),
    )
    await app.state.container.startup()
    try:
        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://testserver") as client:
            response = await client.post(
                "/api/chat/turn",
                json={
                    "session_id": "empty-knowledge-session",
                    "user_id": "u6",
                    "message": "最近学习压力让我很焦虑，而且睡不好。",
                    "metadata": {},
                },
            )
    finally:
        await app.state.container.shutdown()

    payload = response.json()
    assert response.status_code == 200
    assert payload["active_agents"] == ["aalliance", "amood", "aagenda", "ainfo"]
    assert payload["reply"]
