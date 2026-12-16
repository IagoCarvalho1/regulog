"""Ollama embedding-API adapter.

Talks to either a local Ollama daemon (default ``http://localhost:11434``)
or Ollama Cloud (set ``base_url`` accordingly and pass ``api_key``).

Default model: ``mxbai-embed-large`` (1024 dim). Alternatives commonly
available: ``nomic-embed-text`` (768 dim), ``bge-m3`` (1024 dim),
``qwen3-embedding:4b``.

The Ollama embeddings endpoint accepts the model name with the ``:cloud``
suffix when routed via the local daemon to Ollama Cloud — e.g.
``mxbai-embed-large:cloud``. The user's setup uses Ollama Cloud through
the locally running daemon, so the default ``http://localhost:11434`` base
URL works for both local and cloud models.
"""

from __future__ import annotations

import os
from typing import List, Optional


class OllamaEmbedder:
    """HTTP client for the Ollama embeddings endpoint.

    Parameters
    ----------
    model_id:
        Model name as registered on the Ollama daemon (e.g.
        ``"mxbai-embed-large"`` for local, ``"mxbai-embed-large:cloud"``
        for cloud routing).
    base_url:
        Defaults to ``OLLAMA_HOST`` env var or ``http://localhost:11434``.
    api_key:
        Optional bearer token (``OLLAMA_API_KEY``) for Ollama Cloud.
    timeout:
        Per-request timeout in seconds.
    """

    def __init__(
        self,
        model_id: str = "mxbai-embed-large",
        base_url: Optional[str] = None,
        api_key: Optional[str] = None,
        timeout: float = 60.0,
    ) -> None:
        self.model_id = model_id
        self.base_url = (base_url or os.environ.get("OLLAMA_HOST") or "http://localhost:11434").rstrip("/")
        self.api_key = api_key or os.environ.get("OLLAMA_API_KEY")
        self.timeout = timeout

    def __call__(self, text: str) -> List[float]:
        import requests  # type: ignore[import-untyped]

        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"

        response = requests.post(
            f"{self.base_url}/api/embeddings",
            json={"model": self.model_id, "prompt": text},
            headers=headers,
            timeout=self.timeout,
        )
        response.raise_for_status()
        payload = response.json()
        if "embedding" in payload:
            return [float(x) for x in payload["embedding"]]
        if "embeddings" in payload and payload["embeddings"]:
            return [float(x) for x in payload["embeddings"][0]]
        raise RuntimeError(f"Unexpected Ollama embeddings response: {payload!r}")


__all__ = ["OllamaEmbedder"]
