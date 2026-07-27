"""In-process pub/sub for live dashboard updates."""

from __future__ import annotations

import asyncio
from collections import defaultdict
from typing import Any


class EventBus:
    def __init__(self) -> None:
        self._subs: dict[int, set[asyncio.Queue]] = defaultdict(set)

    def subscribe(self, senior_id: int) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=64)
        self._subs[senior_id].add(q)
        return q

    def unsubscribe(self, senior_id: int, q: asyncio.Queue) -> None:
        self._subs[senior_id].discard(q)

    async def publish(self, senior_id: int, event: dict[str, Any]) -> None:
        for q in list(self._subs.get(senior_id, set())):
            try:
                q.put_nowait(event)
            except asyncio.QueueFull:
                try:
                    _ = q.get_nowait()
                except asyncio.QueueEmpty:
                    pass
                try:
                    q.put_nowait(event)
                except asyncio.QueueFull:
                    pass


bus = EventBus()
