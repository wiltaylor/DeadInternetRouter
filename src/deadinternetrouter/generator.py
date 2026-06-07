"""LLM-backed generation of self-contained HTML pages."""

from __future__ import annotations

import re

from openai import AsyncOpenAI

from deadinternetrouter.config import Config
from deadinternetrouter import prompts

_FENCE_RE = re.compile(r"^\s*```[^\n]*\n(.*?)\n```\s*$", re.DOTALL)


def strip_code_fences(text: str) -> str:
    """Remove a wrapping ```lang ... ``` markdown fence if the model added one."""
    match = _FENCE_RE.match(text)
    if match:
        return match.group(1).strip()
    return text.strip()


def _ensure_html(text: str, host: str, path: str) -> str:
    """Wrap stray model output in a minimal skeleton if it isn't a real document."""
    lowered = text.lower()
    if "<html" in lowered or "<!doctype" in lowered:
        return text
    return (
        "<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
        f"<title>{host}{path}</title></head><body>\n{text}\n</body></html>"
    )


class Generator:
    """Wraps an OpenAI-compatible client to produce HTML pages (imagery is inline
    SVG drawn by the model as part of the page, so there is no image endpoint)."""

    def __init__(self, cfg: Config) -> None:
        self.cfg = cfg
        # max_retries=1 keeps a failing backend from stalling a request for a
        # long time (the SDK otherwise retries 5xx several times with backoff).
        self.text_client = AsyncOpenAI(
            base_url=cfg.openai_base_url,
            api_key=cfg.openai_api_key or "none",
            max_retries=1,
        )

    async def generate_page(
        self, *, scheme: str, host: str, path: str, query: dict
    ) -> str:
        resp = await self.text_client.chat.completions.create(
            model=self.cfg.openai_model,
            messages=[
                {"role": "system", "content": prompts.system_prompt()},
                {"role": "user", "content": prompts.user_prompt(scheme, host, path, query)},
            ],
            temperature=self.cfg.temperature,
            max_tokens=self.cfg.max_tokens,
        )
        content = resp.choices[0].message.content or ""
        return _ensure_html(strip_code_fences(content), host, path)
