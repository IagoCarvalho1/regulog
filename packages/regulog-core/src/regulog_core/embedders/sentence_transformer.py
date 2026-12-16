"""sentence-transformers embedder adapter.

Lazy-loads any HuggingFace sentence-transformers model. Default is
`sentence-transformers/all-MiniLM-L6-v2` (384 dimensions). Larger models such
as `BAAI/bge-base-en-v1.5` (768 dimensions) also work.

Requires the ``embedders`` extra: ``uv pip install -e packages/regulog-core[embedders]``.
"""

from __future__ import annotations

from typing import Any, List, Optional


class SentenceTransformerEmbedder:
    """Adapter around `sentence_transformers.SentenceTransformer`.

    Parameters
    ----------
    model_id:
        Any HuggingFace model id loadable by sentence-transformers, e.g.
        ``"sentence-transformers/all-MiniLM-L6-v2"`` or
        ``"BAAI/bge-base-en-v1.5"``.
    device:
        Passed to ``SentenceTransformer``; defaults to library auto-detection.
    """

    def __init__(self, model_id: str = "sentence-transformers/all-MiniLM-L6-v2", device: Optional[str] = None) -> None:
        self.model_id = model_id
        self.device = device
        self._model: Optional[Any] = None

    def _ensure_model(self) -> Any:
        if self._model is None:
            from sentence_transformers import SentenceTransformer  # type: ignore[import-not-found]

            self._model = SentenceTransformer(self.model_id, device=self.device)
        return self._model

    def __call__(self, text: str) -> List[float]:
        model = self._ensure_model()
        vec = model.encode([text], convert_to_numpy=True, normalize_embeddings=False)[0]
        return [float(x) for x in vec.tolist()]


__all__ = ["SentenceTransformerEmbedder"]
