"""Data models for Guardian watches and change events."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from typing import Any


class WatchStatus(str, Enum):
    OK = "ok"
    CHANGED = "changed"
    ERROR = "error"
    NEW = "new"


@dataclass
class Watch:
    """A URL (and optional selector) to monitor for content changes."""

    name: str
    url: str
    selector: str | None = None
    adaptive: bool = False
    adaptive_domain: str | None = None
    stealth: bool = False
    impersonate: str = "chrome"

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Watch:
        return cls(
            name=data["name"],
            url=data["url"],
            selector=data.get("selector"),
            adaptive=data.get("adaptive", False),
            adaptive_domain=data.get("adaptive_domain"),
            stealth=data.get("stealth", False),
            impersonate=data.get("impersonate", "chrome"),
        )


@dataclass
class Snapshot:
    """Stored content snapshot for a watch."""

    watch_name: str
    content_hash: str
    content: str
    captured_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    selector_used: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "watch_name": self.watch_name,
            "content_hash": self.content_hash,
            "content": self.content,
            "captured_at": self.captured_at.isoformat(),
            "selector_used": self.selector_used,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Snapshot:
        return cls(
            watch_name=data["watch_name"],
            content_hash=data["content_hash"],
            content=data["content"],
            captured_at=datetime.fromisoformat(data["captured_at"]),
            selector_used=data.get("selector_used"),
        )


@dataclass
class CheckResult:
    """Outcome of checking a single watch."""

    watch: Watch
    status: WatchStatus
    message: str
    current_content: str | None = None
    previous_content: str | None = None
    error: str | None = None

    @property
    def changed(self) -> bool:
        return self.status == WatchStatus.CHANGED
