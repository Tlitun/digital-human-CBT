from __future__ import annotations

from typing import Protocol

from app.models.domain import KnowledgeChunk


class KnowledgeGateway(Protocol):
    async def retrieve(self, *, query: str, max_results: int = 3) -> list[KnowledgeChunk]:
        ...


class NullKnowledgeGateway:
    async def retrieve(self, *, query: str, max_results: int = 3) -> list[KnowledgeChunk]:
        return []


class StaticKnowledgeGateway:
    def __init__(self, chunks: list[KnowledgeChunk] | None = None) -> None:
        self._chunks = chunks or []

    async def retrieve(self, *, query: str, max_results: int = 3) -> list[KnowledgeChunk]:
        return self._chunks[:max_results]
