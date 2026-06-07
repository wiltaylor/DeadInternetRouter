<p align="center">
  <img src="img/logo.png" alt="DeadInternetRouter" width="320">
</p>

<h1 align="center">DeadInternetRouter</h1>

<p align="center"><em>The web, but it's all made up — on purpose this time.</em></p>

---

## Why would anyone run this?

The [Dead Internet Theory](https://en.wikipedia.org/wiki/Dead_Internet_theory)
says most of the web is already bots talking to bots and AI-generated sludge.
DeadInternetRouter looks at that and says: **stop half-measuring it.**

Point your browser at it and *every* site you visit is hallucinated on demand by
an LLM. Type any URL — `http://totally-real-bank.example`, `http://my-ex's-blog`,
`http://news-that-agrees-with-me.com` — and get a complete, plausible, utterly
fictional website, with working links you can click into an endlessly explorable
fake internet. It's cached, so the fake internet *stays* fake the same way every
time you go back.

Reasons to do this to yourself:

- 🧠 **Research / vibes** — see what "the dead internet" actually feels like.
- 🔌 **Offline-ish entertainment** — a bottomless, surreal web with no ads, no
  cookie banners, no engagement-bait (well, only the engagement-bait it invents).
- 🕵️ **Demos & screenshots** — generate believable-but-fake sites on the fly.
- 😈 **Pranks** — set it as someone's proxy and watch them slowly question reality.

Reasons **not** to: it is not the real internet, it makes things up
*confidently*, and yes, it will cheerfully invent a bank. Don't bank there.

> ⚠️ Everything it serves is fiction. Don't enter real credentials, don't trust a
> single word of it, and only use it on machines/browsers you control.

---

## How it works (in one breath)

It runs [mitmproxy](https://mitmproxy.org/) as your HTTP/HTTPS proxy. Instead of
fetching a page, it asks an OpenAI-compatible LLM to *invent* a complete,
self-contained HTML page (imagery is inline SVG drawn right into the page), caches
it by URL, and returns it. Revisits are instant and identical. Background noise
(captive-portal checks, telemetry, search-suggestions) is passed through or
dropped so it doesn't waste generations.

## Quick start (Docker)

Two stacks ship in the repo — pick one:

- **`local`** — proxy **+ [LocalAI](https://localai.io)** running Gemma on your
  GPU. Fully local & free; nothing leaves your machine.
- **`openrouter`** — just the proxy; text comes from
  [OpenRouter](https://openrouter.ai). No GPU, higher quality, needs an API key.

```bash
cp .env.example .env          # openrouter: set OPENAI_API_KEY · local: set LOCAL_MODEL (optional)

# OpenRouter (proxy only):
just stack-up openrouter

# — or — fully local (proxy + LocalAI/Gemma):
just stack-up local
just models-install           # local only, first run: downloads the text model (a few GB)
```

The `local` stack needs the **NVIDIA Container Toolkit** once (for `--gpus all`):

```bash
sudo pacman -S nvidia-container-toolkit   # your distro's equivalent
sudo nvidia-ctk runtime configure --runtime=docker
sudo systemctl restart docker
```

(No GPU? Set `LOCALAI_IMAGE=localai/localai:latest-cpu` in `.env` and drop the
`gpus: all` line from `docker-compose.local.yml` — slower, but it works.)

## Point your browser at it

1. Set your browser's **HTTP and HTTPS proxy** to `localhost:8899`.
2. **Trust the CA** so HTTPS sites work — import `./certs/mitmproxy-ca-cert.pem`
   (created on first run). `just cert-show` prints per-browser steps; or, with the
   proxy on, just visit <http://mitm.it>.
3. Browse anywhere. First visit to each page takes a few seconds to generate;
   after that it's served instantly from cache. Click the invented links and keep
   going.

### Kick the tires without a browser

```bash
curl -x http://localhost:8899 http://anything-you-like.example/
curl -x http://localhost:8899 http://anything-you-like.example/   # 2nd call = cached, instant
```

## Switching backends

```bash
just stack-up local          # or: openrouter — stopping the other automatically
just stack-down local        # or: openrouter
just stack-logs openrouter   # follow logs
```

Bare `just stack-up` defaults to `local`; set `DIR_BACKEND=openrouter` to flip the
default. Both stacks share the `./certs` CA and the page cache, so you trust the
certificate once and your fake internet persists across backends.

## Configuration (`.env`)

| Variable                | What it does                                            |
| ----------------------- | ------------------------------------------------------- |
| `OPENAI_API_KEY`        | OpenRouter key (required for the `openrouter` stack)    |
| `OPENAI_MODEL`          | OpenRouter model (default `anthropic/claude-haiku-4.5`) |
| `LOCAL_MODEL`           | LocalAI text model (default `gemma-4-e2b-it`)           |
| `DIR_PROXY_PORT`        | Proxy listen port (default `8899`)                      |
| `DIR_MAX_TOKENS`        | Max tokens per page (lower = faster, shorter pages)     |
| `DIR_TEMPERATURE`       | Generation temperature                                  |
| `DIR_PASSTHROUGH_HOSTS` | Extra hosts to send to the *real* internet (CSV)        |

See [`.env.example`](.env.example) for the full annotated list.

## All the recipes

```bash
just                               # list everything (grouped: stack, proxy, models)
just stack-up [local|openrouter]   # build + start a stack (default: local)
just stack-down [local|openrouter] # stop a stack
just stack-logs [local|openrouter] # follow logs
just models-install                # local only: install the default LocalAI model
just cert-show                     # CA trust instructions
just cache-clear                   # wipe the cache (reset the fake internet)
just proxy-run [port]              # run the proxy locally, no Docker (uses .env OPENAI_*)
just deps-install                  # uv sync, for the non-Docker path
```

## Running without Docker

```bash
just deps-install
cp .env.example .env          # set OPENAI_BASE_URL / OPENAI_API_KEY / OPENAI_MODEL
just proxy-run                # http://localhost:8899
just cert-show
```

Works against any OpenAI-compatible text endpoint — Ollama, LM Studio, OpenAI,
OpenRouter, a separately-run LocalAI, whatever.

## Caveats

- It's fiction. All of it. Confidently.
- First load of a page is LLM-speed; lower `DIR_MAX_TOKENS` or use a faster model
  if it drags. Cached pages are instant.
- Only `GET` HTML navigations are generated; other sub-resources return an empty
  `204` (pages are self-contained, so they don't need them).
