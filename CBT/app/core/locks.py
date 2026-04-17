from __future__ import annotations

import asyncio
from collections import defaultdict
from contextlib import asynccontextmanager


class SessionLockManager:
    def __init__(self) -> None:
        self._locks: defaultdict[str, asyncio.Lock] = defaultdict(asyncio.Lock)

    @asynccontextmanager
    async def lock(self, session_id: str):
        lock = self._locks[session_id]
        await lock.acquire()
        try:
            yield
        finally:
            lock.release()
