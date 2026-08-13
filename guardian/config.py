"""Load and validate Guardian watch configurations."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from guardian.models import Watch

DEFAULT_CONFIG_PATH = Path("guardian.yaml")


def load_watches(path: Path | None = None) -> list[Watch]:
    """Load watch definitions from a YAML config file."""
    config_path = path or DEFAULT_CONFIG_PATH
    if not config_path.exists():
        raise FileNotFoundError(
            f"Config not found: {config_path}. Run `guardian init` to create one."
        )

    with config_path.open() as f:
        data: dict[str, Any] = yaml.safe_load(f) or {}

    raw_watches = data.get("watches", [])
    if not raw_watches:
        raise ValueError(f"No watches defined in {config_path}")

    watches: list[Watch] = []
    seen_names: set[str] = set()
    for entry in raw_watches:
        watch = Watch.from_dict(entry)
        if watch.name in seen_names:
            raise ValueError(f"Duplicate watch name: {watch.name}")
        seen_names.add(watch.name)
        watches.append(watch)

    return watches


def write_example_config(path: Path | None = None) -> Path:
    """Write an example guardian.yaml configuration file."""
    config_path = path or DEFAULT_CONFIG_PATH
    example = {
        "watches": [
            {
                "name": "quotes-example",
                "url": "https://quotes.toscrape.com/",
                "selector": ".quote .text",
                "adaptive": True,
            },
            {
                "name": "example-homepage",
                "url": "https://example.com/",
                "selector": "h1",
            },
        ]
    }
    with config_path.open("w") as f:
        yaml.dump(example, f, default_flow_style=False, sort_keys=False)
    return config_path
