# DeadInternetRouter proxy — mitmproxy + the addon, run via uv.
FROM ghcr.io/astral-sh/uv:python3.12-bookworm-slim

WORKDIR /app

# Install dependencies first (cached layer) from the lockfile.
# README.md is required because pyproject declares it as the project readme.
COPY pyproject.toml uv.lock README.md ./
COPY src ./src
RUN uv sync --frozen --no-dev

ENV PATH="/app/.venv/bin:$PATH"

# mitmproxy writes its CA + config here; mount a volume to persist/trust the CA.
ENV DIR_CERT_DIR=/certs
# Default cache location inside the container; mount a volume to persist it.
ENV DIR_CACHE_PATH=/data/cache.db

EXPOSE 8899

# Listen on all interfaces so the container port can be published to the host.
CMD ["uv", "run", "mitmdump", \
     "-s", "src/deadinternetrouter/addon.py", \
     "--listen-host", "0.0.0.0", \
     "--listen-port", "8899", \
     "--set", "confdir=/certs"]
