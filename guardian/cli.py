"""Command-line interface for Guardian."""

from __future__ import annotations

import sys
from pathlib import Path

import click

from guardian.config import DEFAULT_CONFIG_PATH, load_watches, write_example_config
from guardian.models import WatchStatus
from guardian.monitor import Monitor
from guardian.storage import SnapshotStore


def _status_style(status: WatchStatus) -> str:
    return {
        WatchStatus.OK: "green",
        WatchStatus.CHANGED: "yellow",
        WatchStatus.NEW: "blue",
        WatchStatus.ERROR: "red",
    }[status]


@click.group()
@click.version_option(package_name="guardian")
def main() -> None:
    """Guardian — monitor web pages for changes with Scrapling."""


@main.command()
@click.option(
    "--config",
    "-c",
    type=click.Path(exists=False, path_type=Path),
    default=DEFAULT_CONFIG_PATH,
    help="Path to guardian.yaml config file.",
)
def init(config: Path) -> None:
    """Create an example guardian.yaml configuration file."""
    if config.exists():
        click.echo(f"Config already exists: {config}")
        return
    path = write_example_config(config)
    click.echo(f"Created example config: {path}")


@main.command("list")
@click.option(
    "--config",
    "-c",
    type=click.Path(exists=True, path_type=Path),
    default=DEFAULT_CONFIG_PATH,
    help="Path to guardian.yaml config file.",
)
def list_watches(config: Path) -> None:
    """List configured watches and their last known status."""
    watches = load_watches(config)
    store = SnapshotStore()
    store.ensure()

    for watch in watches:
        snapshot = store.get(watch.name)
        if snapshot is None:
            status = "no snapshot"
        else:
            status = f"snapshot @ {snapshot.captured_at.isoformat()}"

        selector = watch.selector or "(full body)"
        click.echo(f"{watch.name}: {watch.url}")
        click.echo(f"  selector: {selector}")
        click.echo(f"  adaptive: {watch.adaptive}")
        click.echo(f"  status: {status}")
        click.echo()


@main.command()
@click.option(
    "--config",
    "-c",
    type=click.Path(exists=True, path_type=Path),
    default=DEFAULT_CONFIG_PATH,
    help="Path to guardian.yaml config file.",
)
@click.option(
    "--watch",
    "-w",
    "watch_name",
    help="Check only this watch name.",
)
@click.option(
    "--verbose",
    "-v",
    is_flag=True,
    help="Show content diff on changes.",
)
def check(config: Path, watch_name: str | None, verbose: bool) -> None:
    """Fetch watched pages and report content changes."""
    watches = load_watches(config)
    if watch_name:
        watches = [w for w in watches if w.name == watch_name]
        if not watches:
            click.echo(f"No watch named '{watch_name}' in config.", err=True)
            sys.exit(1)

    monitor = Monitor()
    results = monitor.check_all(watches)
    exit_code = 0

    for result in results:
        color = _status_style(result.status)
        click.secho(
            f"[{result.status.value}] {result.watch.name}: {result.message}",
            fg=color,
        )
        if verbose and result.changed and result.previous_content and result.current_content:
            click.echo("--- previous ---")
            click.echo(result.previous_content[:1000])
            click.echo("--- current ---")
            click.echo(result.current_content[:1000])
        if result.status == WatchStatus.ERROR:
            exit_code = 1
        if result.changed:
            exit_code = 2

    sys.exit(exit_code)


if __name__ == "__main__":
    main()
