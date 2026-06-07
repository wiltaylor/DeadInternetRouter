"""SQLite-backed cache of generated responses, keyed by normalized URL."""

from __future__ import annotations

import sqlite3
import urllib.parse
from dataclasses import dataclass

_SCHEMA = """
CREATE TABLE IF NOT EXISTS responses (
    url_key      TEXT PRIMARY KEY,
    status       INTEGER NOT NULL,
    content_type TEXT NOT NULL,
    body         BLOB NOT NULL,
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);
"""


@dataclass(frozen=True)
class CachedResponse:
    status: int
    content_type: str
    body: bytes


class Cache:
    """A persistent store mapping normalized URLs to generated responses."""

    def __init__(self, path: str) -> None:
        # mitmproxy's event loop is single-threaded, but allow cross-thread use
        # defensively and enable WAL for better concurrent behaviour.
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.execute("PRAGMA journal_mode=WAL;")
        self._conn.executescript(_SCHEMA)
        self._conn.commit()

    @staticmethod
    def normalize(host: str, path: str) -> str:
        """Build a stable cache key from a host and a request path.

        ``path`` is mitmproxy's ``request.path`` which already includes the query
        string. The scheme is intentionally dropped so http/https map to the same
        page. Query params are sorted for determinism.
        """
        host = host.lower()
        if host.startswith("www."):
            host = host[4:]

        base, _, query = path.partition("?")
        if not base:
            base = "/"

        if query:
            params = sorted(urllib.parse.parse_qsl(query, keep_blank_values=True))
            query = urllib.parse.urlencode(params)
            return f"{host}{base}?{query}"
        return f"{host}{base}"

    def get(self, key: str) -> CachedResponse | None:
        row = self._conn.execute(
            "SELECT status, content_type, body FROM responses WHERE url_key = ?",
            (key,),
        ).fetchone()
        if row is None:
            return None
        status, content_type, body = row
        return CachedResponse(status=status, content_type=content_type, body=bytes(body))

    def put(self, key: str, status: int, content_type: str, body: bytes) -> None:
        # INSERT OR IGNORE: the first generation wins, so concurrent misses on the
        # same URL don't clobber each other and revisits stay byte-identical.
        self._conn.execute(
            "INSERT OR IGNORE INTO responses (url_key, status, content_type, body) "
            "VALUES (?, ?, ?, ?)",
            (key, status, content_type, body),
        )
        self._conn.commit()
