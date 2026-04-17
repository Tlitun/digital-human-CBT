from __future__ import annotations

from typing import Protocol

from app.models.domain import AgentContext, AgentName, AgentResult, AgentTask
from app.models.prompts import PromptRegistry


class BaseAgent(Protocol):
    async def run(self, task: AgentTask, ctx: AgentContext) -> AgentResult:
        ...


class ModelAdapterError(RuntimeError):
    """Raised when a model adapter cannot return structured data."""


class ModelAdapter(Protocol):
    async def generate_json(self, *, agent_name: str, prompt: str, payload: dict) -> dict:
        ...


class StructuredAgent:
    def __init__(
        self,
        *,
        name: AgentName,
        prompt_key: str,
        prompt_registry: PromptRegistry,
        model_adapter: ModelAdapter | None = None,
    ) -> None:
        self.name = name
        self.prompt_key = prompt_key
        self.prompt_registry = prompt_registry
        self.model_adapter = model_adapter

    async def run(self, task: AgentTask, ctx: AgentContext) -> AgentResult:
        payload = self.build_payload(task, ctx)
        if self.model_adapter is not None:
            try:
                data = await self.model_adapter.generate_json(
                    agent_name=self.name.value,
                    prompt=self.prompt_registry.get(self.prompt_key),
                    payload=payload,
                )
                return self.result_from_json(task, ctx, data)
            except Exception:
                pass
        return self.fallback(task, ctx)

    def build_payload(self, task: AgentTask, ctx: AgentContext) -> dict:
        return {
            "goal": task.goal,
            "inputs": task.inputs,
            "constraints": task.constraints,
            "knowledge_refs": [chunk.model_dump(mode="json") for chunk in task.knowledge_refs],
            "context": ctx.model_dump(mode="json"),
        }

    def result_from_json(self, task: AgentTask, ctx: AgentContext, data: dict) -> AgentResult:
        raise NotImplementedError

    def fallback(self, task: AgentTask, ctx: AgentContext) -> AgentResult:
        raise NotImplementedError
