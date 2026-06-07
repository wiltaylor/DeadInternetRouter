"""mitmproxy addon that serves an LLM-generated, cached fake internet.

Run with:  uv run mitmdump -s src/deadinternetrouter/addon.py
mitmproxy loads this module and reads the module-level ``addons`` list below.
"""

from __future__ import annotations

import logging
import urllib.parse

from mitmproxy import http

from deadinternetrouter.cache import Cache
from deadinternetrouter.config import load_config
from deadinternetrouter.generator import Generator

log = logging.getLogger("deadinternetrouter")

# Non-HTML sub-resource extensions stubbed with an empty 204. Pages are fully
# self-contained (imagery is inline SVG), so none of these are ever needed —
# image types are included so stray <img>/favicon requests don't trigger an LLM.
_ASSET_EXTS = (
    ".css", ".js", ".mjs", ".map", ".json", ".xml", ".txt", ".woff",
    ".woff2", ".ttf", ".otf", ".eot", ".wasm",
    ".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp", ".ico", ".svg",
)

# (host suffix, path prefix) endpoints answered with a bare 500 — address-bar /
# search-suggestion noise we want to discard rather than fake or forward.
_BLOCK_500 = (
    ("google.com", "/complete/search"),
)


def _host_of(url: str) -> str:
    return urllib.parse.urlparse(url).hostname or ""


def _path_only(path: str) -> str:
    return path.partition("?")[0].lower()


def _is_asset(path: str) -> bool:
    return _path_only(path).endswith(_ASSET_EXTS)


def _is_blocked(host: str, path: str) -> bool:
    host, path = host.lower(), _path_only(path)
    return any(
        (host == h or host.endswith("." + h)) and path.startswith(p)
        for h, p in _BLOCK_500
    )


def _is_complete(content_type: str, body: bytes) -> bool:
    """Reject obviously-truncated HTML so we don't cache broken pages."""
    if content_type.startswith("text/html"):
        return b"</html>" in body.lower()
    return True


def _host_matches(host: str, patterns: tuple[str, ...]) -> bool:
    """True if host equals a pattern, or (for ``.suffix`` patterns) is in it."""
    host = host.lower()
    for p in patterns:
        if p.startswith("."):
            if host == p[1:] or host.endswith(p):
                return True
        elif host == p:
            return True
    return False


class DeadInternetAddon:
    def __init__(self) -> None:
        self.cfg = load_config()
        self.cache = Cache(self.cfg.cache_path)
        self.gen = Generator(self.cfg)
        self.llm_host = _host_of(self.cfg.openai_base_url)
        log.info(
            "DeadInternetRouter ready: model=%s endpoint=%s cache=%s",
            self.cfg.openai_model,
            self.cfg.openai_base_url,
            self.cfg.cache_path,
        )

    async def request(self, flow: http.HTTPFlow) -> None:
        req = flow.request

        # Never fake our own outbound LLM traffic — let it pass upstream.
        if req.pretty_host == self.llm_host:
            return

        # Captive-portal / telemetry / auth probes: pass through to the real
        # internet instead of wasting an LLM generation on background noise.
        if _host_matches(req.pretty_host, self.cfg.passthrough_hosts):
            return

        # Connectivity checks of the form /generate_204: answer cheaply.
        if _path_only(req.path).endswith("/generate_204"):
            flow.response = http.Response.make(204)
            return

        # Search-suggestion / address-bar noise: discard with a bare 500.
        if _is_blocked(req.pretty_host, req.path):
            flow.response = http.Response.make(500)
            return

        # Only synthesize GET navigations; forms/uploads have nowhere to go.
        if req.method != "GET":
            flow.response = http.Response.make(204)
            return

        # Sub-resources (images, css, js, fonts, …): self-contained pages never
        # need them, so stub with an empty 204 instead of generating anything.
        if _is_asset(req.path):
            flow.response = http.Response.make(204)
            return

        await self._serve(flow, self._make_page)

    async def _serve(self, flow: http.HTTPFlow, make) -> None:
        req = flow.request
        key = self.cache.normalize(req.pretty_host, req.path)

        cached = self.cache.get(key)
        if cached is None:
            try:
                status, content_type, body = await make(req)
            except Exception:  # noqa: BLE001 - surface a 502 instead of crashing
                log.exception("generation failed for %s", req.pretty_url)
                flow.response = http.Response.make(
                    502, b"DeadInternetRouter: generation failed.",
                    {"Content-Type": "text/plain; charset=utf-8"},
                )
                return
            if _is_complete(content_type, body):
                self.cache.put(key, status, content_type, body)
                cached = self.cache.get(key) or _Row(status, content_type, body)
            else:
                # Truncated/incomplete generation: serve it once but don't cache,
                # so a refresh regenerates rather than getting stuck on a broken page.
                log.warning("not caching incomplete response for %s", req.pretty_url)
                cached = _Row(status, content_type, body)

        flow.response = http.Response.make(
            cached.status, cached.body, {"Content-Type": cached.content_type}
        )

    async def _make_page(self, req: http.Request) -> tuple[int, str, bytes]:
        html = await self.gen.generate_page(
            scheme=req.scheme,
            host=req.pretty_host,
            path=req.path,
            query=dict(req.query),
        )
        return 200, "text/html; charset=utf-8", html.encode("utf-8")


class _Row:
    """Fallback row when a freshly-written cache entry can't be read back."""

    __slots__ = ("status", "content_type", "body")

    def __init__(self, status: int, content_type: str, body: bytes) -> None:
        self.status = status
        self.content_type = content_type
        self.body = body


addons = [DeadInternetAddon()]
