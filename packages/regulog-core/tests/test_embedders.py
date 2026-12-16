"""Tests for embedder adapters and the on-disk cache."""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from regulog_core.embedders import CachingEmbedder, KeywordEmbedder


def test_keyword_embedder_basic() -> None:
    emb = KeywordEmbedder(
        cluster_order=["a", "b"],
        positive_words={"a": ["good"], "b": ["fair"]},
        negative_words={"a": ["bad"], "b": ["unfair"]},
    )
    vec = emb("good good fair")
    # Pos word in cluster a counts as 1 (set semantics — uniques), cluster b counts as 1.
    # Pre-normalisation: [1, 1]. L2 norm = sqrt(2). Each dim = 1/sqrt(2).
    assert abs(vec[0] - vec[1]) < 1e-9


def test_keyword_embedder_handles_zero_norm() -> None:
    emb = KeywordEmbedder(
        cluster_order=["a"],
        positive_words={"a": ["good"]},
        negative_words={"a": ["bad"]},
    )
    vec = emb("nothing relevant here")
    assert vec == [0.0]


def test_caching_embedder_caches(tmp_path: Path) -> None:
    calls = {"n": 0}

    def inner(text: str):
        calls["n"] += 1
        return [float(len(text))]

    inner.model_id = "test-inner"  # type: ignore[attr-defined]

    cache = CachingEmbedder(inner, cache_dir=str(tmp_path))
    v1 = cache("hello world")
    v2 = cache("hello world")
    v3 = cache("different text")
    assert v1 == v2 == [11.0]
    assert v3 == [14.0]
    assert calls["n"] == 2  # Only two distinct inputs hit the inner embedder.


def test_caching_embedder_isolated_by_model_id(tmp_path: Path) -> None:
    def inner1(text):
        return [1.0]

    inner1.model_id = "m1"  # type: ignore[attr-defined]

    def inner2(text):
        return [2.0]

    inner2.model_id = "m2"  # type: ignore[attr-defined]

    c1 = CachingEmbedder(inner1, cache_dir=str(tmp_path))
    c2 = CachingEmbedder(inner2, cache_dir=str(tmp_path))
    assert c1("same input") == [1.0]
    assert c2("same input") == [2.0]
