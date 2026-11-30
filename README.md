# Codex Changes

[![CI](https://github.com/Async23/codex-changes/actions/workflows/ci.yml/badge.svg?style=flat-square)](https://github.com/Async23/codex-changes/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Async23/codex-changes?style=flat-square)](https://github.com/Async23/codex-changes/releases/latest)
[![Go](https://img.shields.io/badge/Go-1.25%2B-00ADD8?style=flat-square&logo=go&logoColor=white)](go.mod)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue?style=flat-square)](LICENSE)

**English** · [简体中文](README.zh-CN.md)

A file-first terminal UI for browsing OpenAI Codex edit history — **no Git required**.

When you run Codex in non-Git folders, launch a session from `$HOME`, or let sub-agents edit files across dozens of turns, checking what actually changed means scrolling back through transcripts. `codex-changes` reads Codex's official read-only `app-server` protocol and turns session history (including sub-agents) into a Yazi-style Miller-column browser with syntax-highlighted, word-level diffs.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/diff-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="docs/media/diff-light.svg" />
  <img alt="Codex Changes terminal UI with syntax-highlighted, word-level diff (synthetic demo data)" src="docs/media/diff-light.svg" width="100%" />
</picture>

## Walkthrough Demo

![Interactive walkthrough of Codex Changes using synthetic demo data](docs/media/demo.gif)

## Quick Start

### Install prebuilt binary (macOS / Linux, no Go required)

Downloads the release tarball for your OS/arch (`darwin`/`linux`, `arm64`/`amd64`), verifies its SHA-256 checksum against `checksums.txt`, and installs to `~/.local/bin/codex-changes`:

```bash
curl -fsSL https://raw.githubusercontent.com/Async23/codex-changes/main/install.sh | sh
```

Pin a version or custom directory:

```bash
VERSION=v0.3.0 INSTALL_DIR=/usr/local/bin \
  curl -fsSL https://raw.githubusercontent.com/Async23/codex-changes/main/install.sh | sh
```

### Or install with Go (1.25+)

```bash
go install github.com/Async23/codex-changes/cmd/codex-changes@latest
```

Prebuilt archives are also attached to every [GitHub Release](https://github.com/Async23/codex-changes/releases/latest).

### Try it immediately (no Codex required)

```bash
codex-changes --demo
# Inspect the SVG / TypeScript / JSON syntax & word-diff demo:
codex-changes --demo --thread demo-diff --file overview.svg
```

### Run against your local Codex history

Requires a [Codex CLI](https://github.com/openai/codex) binary supporting `app-server`:

```bash
codex-changes
```

Starting inside a project directory opens that project's session list directly; outside known projects it shows all projects. Explicit `--thread` and `--file` flags always take precedence.

## Highlights

- **Works without Git**: aggregates completed file edits from Codex session history, even for deleted files, non-Git directories, or sessions started from `$HOME`, automatically folding in sub-agent edits with ownership checks.
- **Yazi-style 6-level Miller columns**: drill down across `Project → Session → Directory → File → Edit → Hunk` (up to 3 visible columns) with adaptive column widths, per-level sorting (`,`), line metadata toggles (`m`), and scoped filtering (`/`).
- **Readable terminal diffs**: full-width red/green line backgrounds, word-level emphasis on paired changes, syntax highlighting on added/context lines, CJK & grapheme-safe wrapping, and instant toggle between single-column, side-by-side (`v`), and continuous file timeline (`c`).
- **Strict read-only protocol**: communicates exclusively through allowlisted `codex app-server` read methods (`initialize`, `thread/list`, `thread/read`, `thread/turns/list`). Never reads private SQLite/JSONL internals, never invokes models, never executes commands, and rejects unexpected server requests.
- **Scriptable headless check**: run `codex-changes check --thread <id> [--file <path>]` to inspect file counts, edit counts, and warnings as JSON.

## Screenshots

All screenshots automatically adapt to GitHub's light and dark themes and are rendered strictly from `--demo` synthetic data.

**Multi-project & Miller-column browser (non-Git directories + sub-agent edits)**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/miller-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="docs/media/miller-light.svg" />
  <img alt="Multi-project and directory Miller columns with sub-agent summary" src="docs/media/miller-light.svg" width="100%" />
</picture>

**Continuous multi-turn file timeline & side-by-side diff (`c` + `v`)**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/timeline-split-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="docs/media/timeline-split-light.svg" />
  <img alt="Continuous multi-turn timeline in side-by-side diff mode" src="docs/media/timeline-split-light.svg" width="100%" />
</picture>

**Per-level sorting & line-metadata overlay menus (`,` / `m`)**

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/media/menu-dark.svg" />
  <source media="(prefers-color-scheme: light)" srcset="docs/media/menu-light.svg" />
  <img alt="Per-level sort overlay menu" src="docs/media/menu-light.svg" width="100%" />
</picture>

## Keybindings

| Key | Action |
| --- | --- |
| `h` / `l`, `←` / `→`, `Enter`, `Esc` | Navigate back / enter level |
| `j` / `k`, `↑` / `↓` | Move selection |
| `J` / `K` | Scroll diff preview without switching focus |
| `/` or `f` | Filter the active column (`Esc` clears) |
| `,` / `m` | Open sort menu / line-info menu for the active column |
| `c` | Toggle single-hunk view and continuous file timeline |
| `v` / `w` / `t` | Toggle side-by-side / word wrap / theme (auto → dark → light) |
| `[` / `]` | Jump to previous / next edit |
| `s` / `y` | Switch session / copy full file path |
| `?` / `q` | Toggle help / quit |

## Scope & Boundaries

Data comes strictly from completed Codex `fileChange` records returned by `app-server`. Edits written outside `fileChange` (for example via shell scripts or external tools) are not reconstructed. Line totals (`+` / `-`) represent cumulative edit lines across recorded turns rather than net diff against disk.

## Documentation

- [Chinese README (`README.zh-CN.md`)](README.zh-CN.md)
- [Usage Guide (zh)](docs/usage.md) — full keymap, sorting/metadata menus, CLI flags, preference paths, and scope details
- [Development Guide (zh)](docs/development.md) — module layout, protocol schema notes, diff rendering pipeline, and test suite

## License

[MIT](LICENSE). Independent community project, not affiliated with OpenAI.
