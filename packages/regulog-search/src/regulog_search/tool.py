"""ZVector Search Tool for retrieving regulations."""

import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class RegulationResult:
    """Single regulation search result."""
    id: str
    title: str
    text: str
    domain: str
    rule_type: str
    authority: str
    relevance_score: float


class ZVectorSearchTool:
    """Tool for searching indexed regulations using ZVector."""

    def __init__(self, index_path: Optional[str] = None):
        self.index_path = index_path
        self._index: Optional[Any] = None
        self._regulations: List[Dict[str, Any]] = []

    async def search(
        self,
        query: str,
        top_k: int = 5,
        domain: Optional[str] = None,
    ) -> List[RegulationResult]:
        """Search for relevant regulations.

        If a zvec index is configured at ``index_path`` it is consulted first.
        Falls back to the in-memory keyword search over ``load_regulations()``
        whenever zvec is unavailable, raises, or returns no results — so an
        empty zvec collection does not silently swallow loaded regulations.
        """
        try:
            from regulog_search.zvector_engine import ZVectorRuleIndex
            engine = ZVectorRuleIndex(path=self.index_path)
            results = await engine.search(query, top_k=top_k, domain=domain)
        except Exception as e:
            logger.error(f"ZVector search failed: {e}")
            return self._fallback_search(query, top_k, domain)

        if results:
            return [
                RegulationResult(
                    id=r["id"],
                    title=r.get("title", r["id"]),
                    text=r["text"],
                    domain=r.get("domain", "unknown"),
                    rule_type=r.get("rule_type", "unknown"),
                    authority=r.get("authority", "unknown"),
                    relevance_score=r.get("score", 0.0),
                )
                for r in results
            ]

        if self._regulations:
            return self._fallback_search(query, top_k, domain)
        return []

    def _fallback_search(
        self,
        query: str,
        top_k: int,
        domain: Optional[str],
    ) -> List[RegulationResult]:
        """Simple keyword-based fallback when ZVector is not available."""
        query_words = set(query.lower().split())
        scored = []
        for reg in self._regulations:
            text = f"{reg.get('title', '')} {reg.get('text', '')}".lower()
            score = sum(1 for w in query_words if w in text)
            if domain and reg.get("domain") != domain:
                continue
            if score > 0:
                scored.append((score, reg))
        scored.sort(key=lambda x: x[0], reverse=True)
        return [
            RegulationResult(
                id=r["id"],
                title=r.get("title", r["id"]),
                text=r["text"],
                domain=r.get("domain", "unknown"),
                rule_type=r.get("rule_type", "unknown"),
                authority=r.get("authority", "unknown"),
                relevance_score=float(score) / max(len(query_words), 1),
            )
            for score, r in scored[:top_k]
        ]

    def load_regulations(self, regulations: List[Dict[str, Any]]) -> None:
        """Load regulations into memory for fallback search."""
        self._regulations = regulations
        logger.info(f"Loaded {len(regulations)} regulations into ZVectorSearchTool")
