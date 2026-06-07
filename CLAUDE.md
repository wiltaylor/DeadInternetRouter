# CLAUDE.md

Project context for Claude Code.

## Project Purpose

**DeadInternetRouter** is a worker repo under `~/dev`, coordinated by the
`~/dev/meta` manager instance.

It is a proxy that fakes the entire internet with an LLM: it runs **mitmproxy**
and intercepts every web request, then asks an **OpenAI-compatible** LLM to
generate the requested page on the fly and returns it. Generated responses are
**cached by URL** in SQLite so revisits return identical content.

### Architecture

- `src/deadinternetrouter/addon.py` — the mitmproxy addon (loaded via
  `mitmdump -s`); its async `request` hook short-circuits flows by setting
  `flow.response` before any upstream contact. Exposes `addons = [...]`.
- `config.py` — `.env`/env → frozen `Config` dataclass.
- `cache.py` — SQLite store (`responses` table) + URL normalization.
- `generator.py` — `AsyncOpenAI` wrapper that generates a self-contained HTML
  page (imagery is inline SVG drawn by the model; there is no image endpoint).
- `prompts.py` — pure prompt builders.

Run a Docker stack with `just stack-up local` (proxy + LocalAI/Gemma) or
`just stack-up openrouter` (proxy only, text from OpenRouter) — two compose files
`docker-compose.{local,openrouter}.yml`. Or run locally with `just proxy-run`.
Configure via `.env` (see `.env.example`). Only `GET` HTML
navigations are faked; all non-HTML sub-resources (including images) are stubbed
`204`. Background probe/telemetry hosts pass through (see `passthrough_hosts`).

## Conventions

- **just** — command runner. Add recipes to the `justfile`; split into modules
  under `.just/` as it grows.
- Keep `README.md` user-facing and this file Claude-facing.
