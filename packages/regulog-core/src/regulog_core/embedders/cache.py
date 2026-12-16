"""Disk-backed embedding cache.

The principle assessor re-embeds every exemplar on every input. A benchmark run
(e.g. ~130 scenarios × 8 clusters × 4 exemplars × 5 methods) would
otherwise issue 20,800 model calls. Caching cuts this to one call
per (model, text) pair.

Storage is a single SQLite database at ``.cache/regulog_embeddings.sqlite``
keyed by ``(model_id, sha256(text))``. Vectors are stored as compact
JSON arrays; we expect <2 MB per model for the benchmark.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import threading
from pathlib import Path
from typing import Callable, List, Optional


_SCHEMA = """
CREATE TABLE IF NOT EXISTS embedding_cache (
    model_id   TEXT NOT NULL,
    text_hash  TEXT NOT NULL,
    vector     TEXT NOT NULL,
    created_at REAL NOT NULL,
    PRIMARY KEY (model_id, text_hash)
);
"""


def _hash_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


class CachingEmbedder:
    """Wrap any callable embedder with a persistent SQLite cache.

    Parameters
    ----------
    inner:
        The embedder to wrap. Must be callable as ``inner(text) -> List[float]``.
    model_id:
        Used as the cache partition key. Should be unique per (model + version).
        If not provided, falls back to ``inner.model_id`` or ``repr(inner)``.
    cache_dir:
        Directory holding the SQLite file. Created on demand.
    """

    def __init__(
        self,
        inner: Callable[[str], List[float]],
        model_id: Optional[str] = None,
        cache_dir: str = ".cache",
    ) -> None:
        self.inner = inner
        self.model_id = model_id or getattr(inner, "model_id", repr(inner))
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.cache_dir / "regulog_embeddings.sqlite"
        self._lock = threading.Lock()
        self._init_db()

    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.executescript(_SCHEMA)
            conn.commit()

    def __call__(self, text: str) -> List[float]:
        text_hash = _hash_text(text)
        with self._lock:
            with sqlite3.connect(self.db_path) as conn:
                row = conn.execute(
                    "SELECT vector FROM embedding_cache WHERE model_id = ? AND text_hash = ?",
                    (self.model_id, text_hash),
                ).fetchone()
                if row is not None:
                    return [float(x) for x in json.loads(row[0])]

        vec = self.inner(text)
        if not isinstance(vec, list):
            vec = list(vec)
        with self._lock:
            with sqlite3.connect(self.db_path) as conn:
                conn.execute(
                    "INSERT OR REPLACE INTO embedding_cache (model_id, text_hash, vector, created_at) "
                    "VALUES (?, ?, ?, strftime('%s','now'))",
                    (self.model_id, text_hash, json.dumps(vec)),
                )
                conn.commit()
        return vec

    def stats(self) -> dict:
        with sqlite3.connect(self.db_path) as conn:
            (count,) = conn.execute(
                "SELECT COUNT(*) FROM embedding_cache WHERE model_id = ?",
                (self.model_id,),
            ).fetchone()
        return {"model_id": self.model_id, "entries": count, "db_path": str(self.db_path)}


__all__ = ["CachingEmbedder"]
