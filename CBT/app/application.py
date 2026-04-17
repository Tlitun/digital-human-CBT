from __future__ import annotations

from contextlib import asynccontextmanager
from dataclasses import dataclass

from fastapi import FastAPI

from app.agents.abrain import ABrainAgent
from app.agents.aui import AUIAgent
from app.agents.base_agents import AgendaAgent, AllianceAgent, InfoAgent, MoodAgent
from app.agents.prof_agents import BehavioralActivationAgent, CognitiveAgent, GoalAgent, IssueAgent
from app.config import Settings, get_settings
from app.core.locks import SessionLockManager
from app.core.orchestrator import Orchestrator
from app.core.safety import SafetyService
from app.core.state_machine import CBTStateMachine
from app.integrations.deepseek_client import DeepSeekClient
from app.integrations.knowledge_gateway import KnowledgeGateway, NullKnowledgeGateway
from app.integrations.model_adapter import DeepSeekModelAdapter
from app.models.prompts import PromptRegistry
from app.services.chat_service import ChatService
from app.services.repository import ChatRepository, DatabaseManager


@dataclass
class AppContainer:
    settings: Settings
    db: DatabaseManager
    repository: ChatRepository
    chat_service: ChatService

    async def startup(self) -> None:
        await self.db.create_all()

    async def shutdown(self) -> None:
        await self.db.dispose()


def build_container(
    settings: Settings | None = None,
    *,
    knowledge_gateway: KnowledgeGateway | None = None,
    model_adapter=None,
) -> AppContainer:
    resolved_settings = settings or get_settings()
    db = DatabaseManager(resolved_settings)
    repository = ChatRepository(db.session_factory)
    prompt_registry = PromptRegistry()
    safety_service = SafetyService()
    deepseek_client = DeepSeekClient(resolved_settings)
    resolved_model_adapter = model_adapter or DeepSeekModelAdapter(
        deepseek_client,
        resolved_settings.deepseek_model_name,
    )
    resolved_knowledge_gateway = knowledge_gateway or NullKnowledgeGateway()

    agents = {
        "aalliance": AllianceAgent(prompt_registry, resolved_model_adapter),
        "amood": MoodAgent(prompt_registry, resolved_model_adapter),
        "aagenda": AgendaAgent(prompt_registry, resolved_model_adapter),
        "ainfo": InfoAgent(prompt_registry, resolved_model_adapter),
        "aissue": IssueAgent(prompt_registry, resolved_model_adapter),
        "acog": CognitiveAgent(prompt_registry, resolved_model_adapter),
        "agoal": GoalAgent(prompt_registry, resolved_model_adapter),
        "abehav": BehavioralActivationAgent(prompt_registry, resolved_model_adapter),
    }

    chat_service = ChatService(
        repository=repository,
        aui=AUIAgent(safety_service),
        brain=ABrainAgent(CBTStateMachine(), resolved_knowledge_gateway),
        orchestrator=Orchestrator(agents),
        lock_manager=SessionLockManager(),
        safety_service=safety_service,
        output_regeneration_attempts=resolved_settings.output_regeneration_attempts,
    )
    return AppContainer(
        settings=resolved_settings,
        db=db,
        repository=repository,
        chat_service=chat_service,
    )


def create_app(
    settings: Settings | None = None,
    *,
    knowledge_gateway: KnowledgeGateway | None = None,
    model_adapter=None,
) -> FastAPI:
    container = build_container(
        settings,
        knowledge_gateway=knowledge_gateway,
        model_adapter=model_adapter,
    )
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        app.state.container = container
        await container.startup()
        try:
            yield
        finally:
            await container.shutdown()

    app = FastAPI(title=container.settings.app_name, lifespan=lifespan)
    app.state.container = container

    from app.api.routes import router

    app.include_router(router, prefix=container.settings.api_prefix)
    return app
