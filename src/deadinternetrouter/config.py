"""Configuration loaded from environment / .env into a frozen dataclass."""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

# Hosts that browsers/OSes hit constantly in the background (captive-portal
# checks, telemetry, auth, OCSP). Faking these wastes LLM generations and breaks
# connectivity detection, so they pass through to the real internet. Entries
# beginning with "." match a domain and all of its subdomains.
_DEFAULT_PASSTHROUGH = (
    ".firefox.com",
    ".1password.com",
    ".mozilla.org",
    ".mozilla.com",
    ".mozilla.net",
    "connectivity-check.ubuntu.com",
    "connectivitycheck.gstatic.com",
    "captive.apple.com",
    "www.msftconnecttest.com",
    "www.msftncsi.com",
    "dns.msftncsi.com",
    "clients3.google.com",
    "clients4.google.com",
    "accounts.google.com",
    ".clerk.accounts.dev",
    "clerk.openrouter.ai",
    "ocsp.digicert.com",
)


@dataclass(frozen=True)
class Config:
    """All runtime settings. Constructed once via :func:`load_config`."""

    openai_base_url: str
    openai_api_key: str
    openai_model: str

    proxy_port: int
    cache_path: str
    max_tokens: int
    temperature: float

    passthrough_hosts: tuple[str, ...]


def load_config() -> Config:
    """Load .env (if present) and build a :class:`Config` from the environment."""
    load_dotenv()

    text_base = os.environ.get("OPENAI_BASE_URL", "http://localhost:11434/v1")
    text_key = os.environ.get("OPENAI_API_KEY", "local")

    # Extra passthrough hosts from env extend (don't replace) the built-in list.
    extra = os.environ.get("DIR_PASSTHROUGH_HOSTS", "")
    extra_hosts = tuple(h.strip().lower() for h in extra.split(",") if h.strip())

    return Config(
        openai_base_url=text_base,
        openai_api_key=text_key,
        openai_model=os.environ.get("OPENAI_MODEL", "llama3.2"),
        proxy_port=int(os.environ.get("DIR_PROXY_PORT", "8899")),
        cache_path=os.environ.get("DIR_CACHE_PATH", "./cache.db"),
        max_tokens=int(os.environ.get("DIR_MAX_TOKENS", "8000")),
        temperature=float(os.environ.get("DIR_TEMPERATURE", "0.8")),
        passthrough_hosts=_DEFAULT_PASSTHROUGH + extra_hosts,
    )
