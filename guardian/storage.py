"""Persist snapshots and change history on disk."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from guardian.models import Snapshot


class SnapshotStore:
    """JSON-backed store for watch content snapshots."""

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = data_dir or Path(".guardian")
        self.snapshots_file = self.data_dir / "snapshots.json"
        self.history_file = self.data_dir / "history.jsonl"

    def ensure(self) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        if not self.snapshots_file.exists():
            with self.snapshots_file.open("w") as f:
                json.dump({}, f)

    def _read_snapshots(self) -> dict[str, Any]:
        if not self.snapshots_file.exists():
            return {}
        with self.snapshots_file.open() as f:
            return json.load(f)

    def _write_snapshots(self, data: dict[str, Any]) -> None:
        self.data_dir.mkdir(parents=True, exist_ok=True)
        with self.snapshots_file.open("w") as f:
            json.dump(data, f, indent=2)

    def get(self, watch_name: str) -> Snapshot | None:
        data = self._read_snapshots()
        entry = data.get(watch_name)
        if entry is None:
            return None
        return Snapshot.from_dict(entry)

    def save(self, snapshot: Snapshot) -> None:
        data = self._read_snapshots()
        data[snapshot.watch_name] = snapshot.to_dict()
        self._write_snapshots(data)

    def record_change(
        self,
        watch_name: str,
        old_hash: str,
        new_hash: str,
        old_content: str,
        new_content: str,
    ) -> None:
        self.ensure()
        from datetime import datetime, timezone

        record = {
            "watch_name": watch_name,
            "old_hash": old_hash,
            "new_hash": new_hash,
            "old_content": old_content[:500],
            "new_content": new_content[:500],
            "detected_at": datetime.now(timezone.utc).isoformat(),
        }
        with self.history_file.open("a") as f:
            f.write(json.dumps(record) + "\n")
