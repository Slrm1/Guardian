"""Tests for Guardian monitoring logic."""

from guardian.models import Snapshot, Watch, WatchStatus
from guardian.monitor import Monitor, _content_hash, _normalize_content
from guardian.storage import SnapshotStore


class FakeElement:
    def __init__(self, text: str) -> None:
        self.text = text


class FakePage:
    def __init__(self, selector_map: dict[str, list[FakeElement]]) -> None:
        self._selector_map = selector_map

    def css(self, selector: str, **kwargs) -> list[FakeElement]:
        return self._selector_map.get(selector, [])


def test_content_hash_is_stable() -> None:
    assert _content_hash("hello") == _content_hash("hello")
    assert _content_hash("hello") != _content_hash("world")


def test_normalize_content() -> None:
    elements = [FakeElement("  hello   world  "), FakeElement("foo")]
    assert _normalize_content(elements) == "hello world\nfoo"


def test_check_detects_new_watch(tmp_path) -> None:
    store = SnapshotStore(tmp_path)
    watch = Watch(name="test", url="https://example.com", selector="h1")
    page = FakePage({"h1": [FakeElement("Example Domain")]})

    def fetcher(w: Watch):
        return page

    monitor = Monitor(store=store, fetcher_factory=fetcher)
    result = monitor.check(watch)

    assert result.status == WatchStatus.NEW
    assert store.get("test") is not None


def test_check_detects_no_change(tmp_path) -> None:
    store = SnapshotStore(tmp_path)
    content = "Example Domain"
    store.save(
        Snapshot(
            watch_name="test",
            content_hash=_content_hash(content),
            content=content,
        )
    )

    watch = Watch(name="test", url="https://example.com", selector="h1")
    page = FakePage({"h1": [FakeElement("Example Domain")]})
    monitor = Monitor(store=store, fetcher_factory=lambda w: page)

    result = monitor.check(watch)
    assert result.status == WatchStatus.OK


def test_check_detects_change(tmp_path) -> None:
    store = SnapshotStore(tmp_path)
    store.save(
        Snapshot(
            watch_name="test",
            content_hash=_content_hash("old content"),
            content="old content",
        )
    )

    watch = Watch(name="test", url="https://example.com", selector="h1")
    page = FakePage({"h1": [FakeElement("new content")]})
    monitor = Monitor(store=store, fetcher_factory=lambda w: page)

    result = monitor.check(watch)
    assert result.status == WatchStatus.CHANGED
    assert result.previous_content == "old content"
    assert result.current_content == "new content"
