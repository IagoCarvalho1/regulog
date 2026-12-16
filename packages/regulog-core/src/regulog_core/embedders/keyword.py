"""Keyword-counter embedder used as the simplest baseline for principle assessment.

For each cluster, the vector has one dimension equal to
(positive keyword count) - (negative keyword count), L2-normalised.

This is the embedder the current paper uses for its "semantic similarity"
evaluation; we keep it as a labelled baseline so the comparison is honest.
"""

from __future__ import annotations

import math
import re
from typing import Dict, Iterable, List, Sequence


_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _tokenize(text: str) -> List[str]:
    return _TOKEN_RE.findall(text.lower())


class KeywordEmbedder:
    """Deterministic bag-of-clusters embedder.

    Parameters
    ----------
    cluster_order:
        Ordered cluster ids (each becomes one dimension of the vector).
    positive_words / negative_words:
        Per-cluster keyword sets. Words are matched against lower-cased,
        whitespace-tokenised input.
    """

    model_id = "keyword-cluster-v1"

    def __init__(
        self,
        cluster_order: Sequence[str],
        positive_words: Dict[str, Iterable[str]],
        negative_words: Dict[str, Iterable[str]],
    ) -> None:
        self.cluster_order = list(cluster_order)
        self.positive_words = {k: set(map(str.lower, v)) for k, v in positive_words.items()}
        self.negative_words = {k: set(map(str.lower, v)) for k, v in negative_words.items()}

    def __call__(self, text: str) -> List[float]:
        tokens = set(_tokenize(text))
        vec: List[float] = []
        for cluster in self.cluster_order:
            pos = sum(1 for w in tokens if w in self.positive_words.get(cluster, set()))
            neg = sum(1 for w in tokens if w in self.negative_words.get(cluster, set()))
            vec.append(float(pos - neg))
        norm = math.sqrt(sum(v * v for v in vec))
        if norm == 0.0:
            return vec
        return [v / norm for v in vec]


__all__ = ["KeywordEmbedder"]
