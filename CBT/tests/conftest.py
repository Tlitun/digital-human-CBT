from __future__ import annotations

from pathlib import Path
from uuid import uuid4

import pytest
from httpx import ASGITransport, AsyncClient

from app.application import create_app
from app.config import Settings
from app.integrations.knowledge_gateway import StaticKnowledgeGateway
from app.models.domain import KnowledgeChunk


class FailingModelAdapter:
    async def generate_json(self, *, agent_name: str, prompt: str, payload: dict):
        raise RuntimeError("Simulated model failure.")


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.fixture
async def app():
    runtime_dir = Path.cwd() / "test_runtime"
    runtime_dir.mkdir(exist_ok=True)
    db_path = runtime_dir / f"{uuid4().hex}.db"
    settings = Settings(
        database_url=f"sqlite+aiosqlite:///{db_path.as_posix()}",
        api_prefix="/api",
    )
    knowledge_gateway = StaticKnowledgeGateway(
        [
            KnowledgeChunk(
                source="cbt_handbook",
                content="CBT links activating events, automatic thoughts, emotions, and behaviors.",
                score=0.95,
            )
        ]
    )
    app = create_app(
        settings,
        knowledge_gateway=knowledge_gateway,
        model_adapter=FailingModelAdapter(),
    )
    await app.state.container.startup()
    try:
        yield app
    finally:
        await app.state.container.shutdown()


@pytest.fixture
async def client(app):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as client:
        yield client
