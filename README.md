# Guardian

A web content guardian that monitors pages for changes using [Scrapling](https://github.com/D4Vinci/Scrapling)'s adaptive scraping framework.

Guardian watches URLs (with optional CSS selectors), captures content snapshots, and alerts you when monitored content changes. With Scrapling's adaptive mode, selectors survive website redesigns — Guardian relocates elements automatically when page structure shifts.

## Features

- **Change detection** — SHA-256 content hashing with snapshot history
- **Adaptive scraping** — resilient element tracking via Scrapling's `adaptive` mode
- **Flexible fetchers** — standard HTTP (`Fetcher`) or stealth browser (`StealthyFetcher`) for protected sites
- **YAML configuration** — define multiple watches in `guardian.yaml`
- **CLI** — `init`, `list`, and `check` commands with exit codes for CI integration

## Installation

```bash
pip install -e ".[dev]"

# Install Scrapling browser dependencies (required for fetchers)
scrapling install
```

## Quick Start

```bash
# Create an example config
guardian init

# List configured watches
guardian list

# Check all watches (first run captures baseline snapshots)
guardian check

# Check again — reports changes since last run
guardian check --verbose
```

## Configuration

Example `guardian.yaml`:

```yaml
watches:
  - name: quotes-example
    url: https://quotes.toscrape.com/
    selector: .quote .text
    adaptive: true

  - name: example-homepage
    url: https://example.com/
    selector: h1

  - name: protected-page
    url: https://example.com/protected
    selector: .content
    stealth: true
    adaptive: true
```

| Field | Required | Description |
|-------|----------|-------------|
| `name` | yes | Unique identifier for the watch |
| `url` | yes | Page URL to monitor |
| `selector` | no | CSS selector (defaults to full `body` text) |
| `adaptive` | no | Enable Scrapling adaptive element relocation |
| `adaptive_domain` | no | Custom domain for adaptive data isolation |
| `stealth` | no | Use `StealthyFetcher` instead of HTTP |
| `impersonate` | no | Browser TLS fingerprint (default: `chrome`) |

## Exit Codes

| Code | Meaning |
|------|---------|
| 0 | All watches unchanged |
| 1 | At least one watch errored |
| 2 | At least one watch changed |

Use in CI pipelines:

```bash
guardian check || [ $? -eq 2 ]
```

## How It Works

1. Guardian fetches each watched URL using Scrapling
2. Content is extracted via CSS selector (or full body)
3. A SHA-256 hash is compared against the stored snapshot in `.guardian/`
4. On first run, a baseline snapshot is saved
5. On subsequent runs, changes are detected and logged to `.guardian/history.jsonl`

With `adaptive: true`, Scrapling remembers element fingerprints on first match (`auto_save`) and relocates them when selectors break after site updates.

## Development

```bash
pip install -e ".[dev]"
pytest
```

## License

MIT

## Acknowledgments

Built on [Scrapling](https://github.com/D4Vinci/Scrapling) by Karim Shoair.
