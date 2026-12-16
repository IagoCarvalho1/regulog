"""ZVector Rule Index for semantic search over regulations.

Uses sentence-transformers for embeddings and zvec for storage.
"""

import logging
from typing import Dict, List, Any, Optional

import zvec

logger = logging.getLogger(__name__)


class ZVectorRuleIndex:
    """Semantic search index for regulatory rules using ZVector."""

    def __init__(self, path: Optional[str] = None, dimension: int = 384):
        self.path = path or "./regulog_regulations"
        self.dimension = dimension
        self._collection: Optional[zvec.Collection] = None
        self._model: Optional[Any] = None
        self._regulations: List[Dict[str, Any]] = []

    def _init_model(self) -> None:
        """Lazy-load the embedding model."""
        if self._model is not None:
            return
        try:
            from sentence_transformers import SentenceTransformer
            self._model = SentenceTransformer("all-MiniLM-L6-v2")
            logger.info("Loaded embedding model: all-MiniLM-L6-v2")
        except Exception as e:
            logger.error(f"Failed to load embedding model: {e}")
            raise

    def _init_collection(self) -> None:
        """Lazy-load ZVector collection."""
        if self._collection is not None:
            return
        try:
            from pathlib import Path
            if Path(self.path).exists():
                self._collection = zvec.open(self.path)
                logger.info(f"ZVector collection opened from {self.path}")
            else:
                schema = zvec.CollectionSchema(
                    name="regulog_regulations",
                    fields=[
                        zvec.FieldSchema("id", zvec.DataType.STRING),
                        zvec.FieldSchema("rule_text", zvec.DataType.STRING),
                        zvec.FieldSchema("domain", zvec.DataType.STRING),
                        zvec.FieldSchema("rule_type", zvec.DataType.STRING),
                        zvec.FieldSchema("authority", zvec.DataType.STRING),
                    ],
                    vectors=zvec.VectorSchema(
                        name="embedding",
                        data_type=zvec.DataType.VECTOR_FP32,
                        dimension=self.dimension,
                        index_param=zvec.HnswIndexParam(),
                    ),
                )
                self._collection = zvec.create_and_open(self.path, schema)
                logger.info(f"ZVector collection created at {self.path}")
        except Exception as e:
            logger.error(f"Failed to initialize ZVector: {e}")
            raise

    async def index_regulations(self, regulations: List[Dict[str, Any]]) -> None:
        """Bulk index regulations into ZVector."""
        self._init_model()
        self._init_collection()
        self._regulations = regulations

        texts = [r["text"] for r in regulations]
        embeddings = self._model.encode(texts)

        docs = []
        for i, reg in enumerate(regulations):
            emb = embeddings[i].tolist() if hasattr(embeddings[i], "tolist") else list(embeddings[i])
            docs.append(zvec.Doc(
                id=reg["id"],
                fields={
                    "id": reg["id"],
                    "rule_text": reg["text"],
                    "domain": reg.get("domain", "unknown"),
                    "rule_type": reg.get("rule_type", "unknown"),
                    "authority": reg.get("authority", "unknown"),
                },
                vectors={"embedding": emb},
            ))

        self._collection.insert(docs)
        self._collection.optimize()
        logger.info(f"Indexed {len(regulations)} regulations into ZVector")

    async def search(
        self,
        query: str,
        top_k: int = 5,
        domain: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Semantic search with optional domain filter."""
        self._init_model()
        self._init_collection()

        query_embedding = self._model.encode([query])[0]
        query_embedding = query_embedding.tolist() if hasattr(query_embedding, "tolist") else list(query_embedding)

        filter_expr = f"domain == '{domain}'" if domain else None
        results = self._collection.query(
            vectors=zvec.VectorQuery(
                field_name="embedding",
                vector=query_embedding,
            ),
            topk=top_k,
            filter=filter_expr,
            output_fields=["id", "rule_text", "domain", "rule_type", "authority"],
        )

        return [
            {
                "id": r.fields.get("id", r.id),
                "text": r.fields.get("rule_text", ""),
                "domain": r.fields.get("domain", "unknown"),
                "rule_type": r.fields.get("rule_type", "unknown"),
                "authority": r.fields.get("authority", "unknown"),
                "score": r.score,
            }
            for r in results
        ]

    def save(self, path: str) -> None:
        """Persist the index to disk."""
        if self._collection:
            self._collection.flush()
            logger.info(f"ZVector index flushed to {path}")
