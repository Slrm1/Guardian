"""Core monitoring logic using Scrapling fetchers."""

from __future__ import annotations

import hashlib
import logging
from typing import Callable

from guardian.models import CheckResult, Snapshot, Watch, WatchStatus
from guardian.storage import SnapshotStore

logger = logging.getLogger(__name__)


def _content_hash(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def _normalize_content(elements: list) -> str:
    """Join extracted element text into a stable, comparable string."""
    parts: list[str] = []
    for element in elements:
        text = element.text if hasattr(element, "text") else str(element)
        parts.append(" ".join(text.split()))
    return "\n".join(parts)


class Monitor:
    """Fetches watched pages and detects content changes."""

    def __init__(
        self,
        store: SnapshotStore | None = None,
        fetcher_factory: Callable | None = None,
    ) -> None:
        self.store = store or SnapshotStore()
        self.store.ensure()
        self._fetcher_factory = fetcher_factory

    def _fetch_page(self, watch: Watch):
        """Fetch a page using Scrapling, optionally with stealth mode."""
        if self._fetcher_factory is not None:
            return self._fetcher_factory(watch)

        if watch.stealth:
            from scrapling.fetchers import StealthyFetcher

            StealthyFetcher.adaptive = watch.adaptive
            return StealthyFetcher.fetch(watch.url, headless=True)

        from scrapling.fetchers import Fetcher

        if watch.adaptive:
            Fetcher.adaptive = True
            if watch.adaptive_domain:
                Fetcher.configure(adaptive_domain=watch.adaptive_domain)

        return Fetcher.get(watch.url, impersonate=watch.impersonate)

    def _extract_content(self, page, watch: Watch) -> tuple[str, str | None]:
        """Extract monitored content from a Scrapling response page."""
        if watch.selector:
            if watch.adaptive:
                elements = page.css(watch.selector, adaptive=True)
                if not elements:
                    elements = page.css(watch.selector, auto_save=True)
            else:
                elements = page.css(watch.selector)
            if not elements:
                raise ValueError(f"Selector matched nothing: {watch.selector}")
            return _normalize_content(elements), watch.selector

        body = page.css("body")
        if not body:
            raise ValueError("Page has no body element")
        return _normalize_content(body), None

    def check(self, watch: Watch) -> CheckResult:
        """Fetch a watch target and compare against the stored snapshot."""
        try:
            page = self._fetch_page(watch)
            content, selector_used = self._extract_content(page, watch)
            content_hash = _content_hash(content)
            previous = self.store.get(watch.name)

            if previous is None:
                snapshot = Snapshot(
                    watch_name=watch.name,
                    content_hash=content_hash,
                    content=content,
                    selector_used=selector_used,
                )
                self.store.save(snapshot)
                return CheckResult(
                    watch=watch,
                    status=WatchStatus.NEW,
                    message="First snapshot captured.",
                    current_content=content,
                )

            if content_hash == previous.content_hash:
                return CheckResult(
                    watch=watch,
                    status=WatchStatus.OK,
                    message="No change detected.",
                    current_content=content,
                    previous_content=previous.content,
                )

            self.store.record_change(
                watch.name,
                previous.content_hash,
                content_hash,
                previous.content,
                content,
            )
            snapshot = Snapshot(
                watch_name=watch.name,
                content_hash=content_hash,
                content=content,
                selector_used=selector_used,
            )
            self.store.save(snapshot)
            return CheckResult(
                watch=watch,
                status=WatchStatus.CHANGED,
                message="Content changed.",
                current_content=content,
                previous_content=previous.content,
            )

        except Exception as exc:
            logger.exception("Failed to check watch %s", watch.name)
            return CheckResult(
                watch=watch,
                status=WatchStatus.ERROR,
                message=str(exc),
                error=str(exc),
            )

    def check_all(self, watches: list[Watch]) -> list[CheckResult]:
        return [self.check(watch) for watch in watches]
