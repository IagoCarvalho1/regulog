"""Embedder adapters for the principle assessor.

The `PrincipleAssessor` accepts any `Callable[[str], List[float]]`. This
package supplies three concrete adapters plus a disk-backed cache:

* `KeywordEmbedder` — the deterministic bag-of-words counter used as the
  simplest baseline.
* `SentenceTransformerEmbedder` — wraps any `sentence-transformers` model.
* `OllamaEmbedder` — HTTP client for the Ollama embedding endpoint.

Wrap any of these in `CachingEmbedder` to memoize calls across runs.
"""

from regulog_core.embedders.cache import CachingEmbedder
from regulog_core.embedders.keyword import KeywordEmbedder
from regulog_core.embedders.ollama import OllamaEmbedder
from regulog_core.embedders.sentence_transformer import SentenceTransformerEmbedder

__all__ = [
    "CachingEmbedder",
    "KeywordEmbedder",
    "OllamaEmbedder",
    "SentenceTransformerEmbedder",
]
