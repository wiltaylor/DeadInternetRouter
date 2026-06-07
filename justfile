# DeadInternetRouter — worker repo under ~/dev

set dotenv-load := true

# LocalAI model gallery port (host) used by the model-install recipes.
localai_port := env("LOCALAI_PORT", "8081")

# Which stack to run: "local" (Gemma via LocalAI) or "openrouter".
backend := env("DIR_BACKEND", "local")

[default, private]
main:
	@just --list

# Sync the venv and install the package (editable, for local non-Docker runs)
[group('proxy')]
deps-install:
	uv sync

# Run the proxy locally without Docker (browser proxy -> localhost:<port>)
[group('proxy')]
proxy-run port=env("DIR_PROXY_PORT", "8899"):
	uv run mitmdump -s src/deadinternetrouter/addon.py --listen-port {{port}}

# Show the mitmproxy CA cert path and browser trust instructions
[group('proxy')]
cert-show:
	@echo "CA cert (Docker stack): ./certs/mitmproxy-ca-cert.pem"
	@echo "CA cert (local run):    $HOME/.mitmproxy/mitmproxy-ca-cert.pem"
	@echo "(Created on first run — start the proxy once if it is missing.)"
	@echo ""
	@echo "Firefox: Settings > Privacy & Security > Certificates > View Certificates"
	@echo "         > Authorities > Import the .pem, trust it to identify websites."
	@echo "Chrome/Chromium (Linux):"
	@echo "  certutil -d sql:\$HOME/.pki/nssdb -A -t 'C,,' -n mitmproxy \\"
	@echo "    -i ./certs/mitmproxy-ca-cert.pem   # needs nss-tools"
	@echo "Or, with the proxy running, browse http://mitm.it and follow the steps."

# Delete the local page cache (reset the fake internet; Docker uses a volume)
[group('proxy')]
cache-clear:
	rm -f "${DIR_CACHE_PATH:-./cache.db}" "${DIR_CACHE_PATH:-./cache.db}-wal" "${DIR_CACHE_PATH:-./cache.db}-shm"

# Build images and start a stack (backend="local" or "openrouter")
[group('stack')]
stack-up backend=backend: localai-volumes-ensure
	docker compose -f docker-compose.{{backend}}.yml up -d --build --remove-orphans
	@echo "Backend: {{backend}} — proxy on localhost:${DIR_PROXY_PORT:-8899}; trust ./certs/mitmproxy-ca-cert.pem"
	@echo "(local backend: run 'just models-install' once to download the text model)"

# Stop a stack (backend="local" or "openrouter")
[group('stack')]
stack-down backend=backend:
	docker compose -f docker-compose.{{backend}}.yml down

# Follow a stack's logs (backend="local" or "openrouter")
[group('stack')]
stack-logs backend=backend:
	docker compose -f docker-compose.{{backend}}.yml logs -f

# Ensure the LocalAI model/backend volumes exist (compose treats them as external)
[private]
localai-volumes-ensure:
	docker volume create localai-models > /dev/null
	docker volume create localai-backends > /dev/null

# Install one model from the LocalAI gallery (e.g. gemma-4-e2b-it)
[group('models')]
model-install model:
	curl -fsS http://localhost:{{localai_port}}/models/apply \
		-H 'Content-Type: application/json' \
		-d '{"id": "{{model}}"}'
	@echo "\nInstalling {{model}} — follow 'just stack-logs'"

# Install the default LocalAI text model (smallest Gemma 4)
[group('models')]
models-install: (model-install env("LOCALAI_TEXT_MODEL", "gemma-4-e2b-it"))
