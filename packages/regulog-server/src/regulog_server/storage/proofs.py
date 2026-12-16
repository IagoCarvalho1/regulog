"""Pluggable proof persistence.

The HTTP layer never touches a filesystem path or an S3 bucket directly — it
acquires a :class:`ProofStore` through the FastAPI app state and calls a
three-method async interface (:meth:`put`, :meth:`get`, :meth:`list`). That
indirection is what lets a single ``regulog-server`` deployment swap between a
local filesystem (development), object storage (production read replicas),
and Postgres (full SQL queryability) without code changes.

The :func:`proof_store_from_url` factory parses a URL scheme and returns the
right backend, raising :class:`ValueError` for unknown schemes and
:class:`ImportError` when an opt-in extra (``boto3``, ``asyncpg``) is missing.
"""

from __future__ import annotations

import asyncio
import json
import re
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse


# ---------------------------------------------------------------------------
# ABC
# ---------------------------------------------------------------------------


class ProofStore(ABC):
    """Async key-value-ish persistence interface for proof records.

    Implementations must be safe to share across coroutines and must not block
    the event loop on I/O — the filesystem backend offloads ``write_text`` /
    ``read_text`` to a thread, the S3 and Postgres backends use their native
    async clients.
    """

    @abstractmethod
    async def put(self, record: Dict[str, Any]) -> str:
        """Persist a proof record. Returns the proof_id used as the key."""

    @abstractmethod
    async def get(self, proof_id: str) -> Optional[Dict[str, Any]]:
        """Fetch a proof record by id; returns ``None`` if not found."""

    @abstractmethod
    async def list(self, *, limit: int = 100) -> List[Dict[str, Any]]:
        """Enumerate up to ``limit`` records (most-recent-first if available)."""

    async def close(self) -> None:  # pragma: no cover - default no-op
        """Release any underlying client resources. Default is a no-op."""
        return None


# ---------------------------------------------------------------------------
# Filesystem backend
# ---------------------------------------------------------------------------


_VALID_PROOF_ID = re.compile(r"^[A-Za-z0-9_.\-]+$")


def _validate_proof_id(proof_id: str) -> str:
    """Reject anything containing path separators or shell metacharacters.

    The filesystem backend writes ``<root>/<proof_id>.json``; without this
    check a hostile caller could escape the proofs directory by feeding in
    ``../../etc/passwd``. Other backends inherit the same constraint for
    consistency — there is no good reason for a real proof ID to contain
    weird characters.
    """
    if not proof_id or not _VALID_PROOF_ID.match(proof_id):
        raise ValueError(f"invalid proof_id: {proof_id!r}")
    return proof_id


class FileSystemProofStore(ProofStore):
    """Single-node proof persistence on the local filesystem.

    Writes one JSON file per proof under ``root/`` named ``<proof_id>.json``.
    Suitable for development, single-replica deployments, and CI; not suitable
    for multi-pod production.
    """

    def __init__(self, root: Path | str) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    def _path_for(self, proof_id: str) -> Path:
        return self.root / f"{_validate_proof_id(proof_id)}.json"

    async def put(self, record: Dict[str, Any]) -> str:
        proof_id = str(record.get("proof_id") or "")
        if not proof_id:
            raise ValueError("record is missing proof_id")
        path = self._path_for(proof_id)
        payload = json.dumps(record, indent=2, sort_keys=False)
        await asyncio.to_thread(path.write_text, payload)
        return proof_id

    async def get(self, proof_id: str) -> Optional[Dict[str, Any]]:
        path = self._path_for(proof_id)
        if not path.exists():
            return None
        text = await asyncio.to_thread(path.read_text)
        return json.loads(text)

    async def list(self, *, limit: int = 100) -> List[Dict[str, Any]]:
        def _walk() -> List[Dict[str, Any]]:
            paths = sorted(
                self.root.glob("*.json"),
                key=lambda p: p.stat().st_mtime,
                reverse=True,
            )[:limit]
            out: List[Dict[str, Any]] = []
            for p in paths:
                try:
                    out.append(json.loads(p.read_text()))
                except (OSError, json.JSONDecodeError):
                    continue
            return out

        return await asyncio.to_thread(_walk)


# ---------------------------------------------------------------------------
# S3 backend (optional, [s3] extras)
# ---------------------------------------------------------------------------


class S3ProofStore(ProofStore):
    """Append-only proof persistence on S3-compatible object storage.

    Activated by ``proof_store=s3://<bucket>[/<prefix>]``. Requires the
    ``[s3]`` extras (``boto3``). Calls are offloaded to a thread because
    ``boto3`` is synchronous; for very high throughput, swap to ``aioboto3``
    in a derived class.
    """

    def __init__(self, bucket: str, prefix: str = "") -> None:
        try:
            import boto3  # type: ignore[import-not-found]
        except ImportError as exc:  # pragma: no cover - exercised only without extras
            raise ImportError(
                "S3ProofStore requires the [s3] extras: "
                "pip install 'regulog-server[s3]'"
            ) from exc
        self.bucket = bucket
        self.prefix = prefix.strip("/")
        self._client = boto3.client("s3")

    def _key_for(self, proof_id: str) -> str:
        proof_id = _validate_proof_id(proof_id)
        return f"{self.prefix}/{proof_id}.json" if self.prefix else f"{proof_id}.json"

    async def put(self, record: Dict[str, Any]) -> str:
        proof_id = str(record.get("proof_id") or "")
        if not proof_id:
            raise ValueError("record is missing proof_id")
        body = json.dumps(record, indent=2, sort_keys=False).encode("utf-8")

        def _put() -> None:
            self._client.put_object(
                Bucket=self.bucket,
                Key=self._key_for(proof_id),
                Body=body,
                ContentType="application/json",
            )

        await asyncio.to_thread(_put)
        return proof_id

    async def get(self, proof_id: str) -> Optional[Dict[str, Any]]:
        def _get() -> Optional[Dict[str, Any]]:
            try:
                resp = self._client.get_object(
                    Bucket=self.bucket, Key=self._key_for(proof_id),
                )
            except self._client.exceptions.NoSuchKey:  # type: ignore[attr-defined]
                return None
            except Exception as exc:  # pragma: no cover - boto3 surfaces many errs
                code = getattr(getattr(exc, "response", {}), "get", lambda *_: None)("Error", {}).get("Code")  # type: ignore[union-attr]
                if code in {"NoSuchKey", "404"}:
                    return None
                raise
            return json.loads(resp["Body"].read().decode("utf-8"))

        return await asyncio.to_thread(_get)

    async def list(self, *, limit: int = 100) -> List[Dict[str, Any]]:
        def _list() -> List[Dict[str, Any]]:
            kwargs: Dict[str, Any] = {"Bucket": self.bucket, "MaxKeys": limit}
            if self.prefix:
                kwargs["Prefix"] = f"{self.prefix}/"
            resp = self._client.list_objects_v2(**kwargs)
            out: List[Dict[str, Any]] = []
            for obj in sorted(
                resp.get("Contents", []),
                key=lambda o: o.get("LastModified") or 0,
                reverse=True,
            )[:limit]:
                key = obj["Key"]
                body = self._client.get_object(Bucket=self.bucket, Key=key)["Body"].read()
                try:
                    out.append(json.loads(body.decode("utf-8")))
                except json.JSONDecodeError:
                    continue
            return out

        return await asyncio.to_thread(_list)


# ---------------------------------------------------------------------------
# Postgres backend (optional, [postgres] extras)
# ---------------------------------------------------------------------------


class PostgresProofStore(ProofStore):
    """Proof persistence in a Postgres ``proofs`` table.

    Activated by ``proof_store=postgres://...`` or ``postgresql://...``.
    Requires the ``[postgres]`` extras (``asyncpg``). The first call lazily
    creates a connection pool and bootstraps the schema if missing::

        CREATE TABLE IF NOT EXISTS proofs (
            proof_id TEXT PRIMARY KEY,
            record   JSONB NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )

    Schema migrations beyond the bootstrap are out of scope — production
    deployments should manage the DDL through their existing migration tool.
    """

    SCHEMA = """
        CREATE TABLE IF NOT EXISTS proofs (
            proof_id TEXT PRIMARY KEY,
            record   JSONB NOT NULL,
            created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
        )
    """

    def __init__(self, dsn: str) -> None:
        try:
            import asyncpg  # type: ignore[import-not-found]  # noqa: F401
        except ImportError as exc:  # pragma: no cover - exercised only without extras
            raise ImportError(
                "PostgresProofStore requires the [postgres] extras: "
                "pip install 'regulog-server[postgres]'"
            ) from exc
        self.dsn = dsn
        self._pool: Optional[Any] = None
        self._init_lock = asyncio.Lock()

    async def _ensure_pool(self) -> Any:
        if self._pool is not None:
            return self._pool
        async with self._init_lock:
            if self._pool is not None:
                return self._pool
            import asyncpg  # type: ignore[import-not-found]
            self._pool = await asyncpg.create_pool(self.dsn)
            async with self._pool.acquire() as conn:
                await conn.execute(self.SCHEMA)
            return self._pool

    async def put(self, record: Dict[str, Any]) -> str:
        proof_id = str(record.get("proof_id") or "")
        if not proof_id:
            raise ValueError("record is missing proof_id")
        _validate_proof_id(proof_id)
        pool = await self._ensure_pool()
        async with pool.acquire() as conn:
            await conn.execute(
                "INSERT INTO proofs (proof_id, record) VALUES ($1, $2) "
                "ON CONFLICT (proof_id) DO UPDATE SET record = EXCLUDED.record",
                proof_id,
                json.dumps(record),
            )
        return proof_id

    async def get(self, proof_id: str) -> Optional[Dict[str, Any]]:
        _validate_proof_id(proof_id)
        pool = await self._ensure_pool()
        async with pool.acquire() as conn:
            row = await conn.fetchrow(
                "SELECT record FROM proofs WHERE proof_id = $1", proof_id,
            )
        if row is None:
            return None
        record = row["record"]
        if isinstance(record, str):
            return json.loads(record)
        return dict(record)

    async def list(self, *, limit: int = 100) -> List[Dict[str, Any]]:
        pool = await self._ensure_pool()
        async with pool.acquire() as conn:
            rows = await conn.fetch(
                "SELECT record FROM proofs ORDER BY created_at DESC LIMIT $1",
                limit,
            )
        out: List[Dict[str, Any]] = []
        for row in rows:
            rec = row["record"]
            out.append(json.loads(rec) if isinstance(rec, str) else dict(rec))
        return out

    async def close(self) -> None:
        if self._pool is not None:
            await self._pool.close()
            self._pool = None


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------


def proof_store_from_url(url: str) -> ProofStore:
    """Materialise the right :class:`ProofStore` for a configured URL.

    Recognised schemes:

    * ``fs://<absolute_path>`` — :class:`FileSystemProofStore`.
    * ``file://<absolute_path>`` — alias for ``fs://``.
    * ``s3://<bucket>[/<prefix>]`` — :class:`S3ProofStore` (extras ``[s3]``).
    * ``postgres://...`` / ``postgresql://...`` — :class:`PostgresProofStore`
      (extras ``[postgres]``).

    A bare path with no scheme is treated as a filesystem location.
    """
    if "://" not in url:
        return FileSystemProofStore(url)

    parsed = urlparse(url)
    scheme = parsed.scheme.lower()

    if scheme in {"fs", "file"}:
        # urlparse drops the leading slash into ``path`` but keeps an empty
        # ``netloc``; rejoin so ``fs:///tmp/regulog`` becomes ``/tmp/regulog``.
        path = parsed.path or parsed.netloc
        if parsed.netloc and parsed.path:
            path = f"/{parsed.netloc}{parsed.path}"
        return FileSystemProofStore(path or "/tmp/regulog/proofs")

    if scheme == "s3":
        bucket = parsed.netloc
        prefix = parsed.path.lstrip("/")
        if not bucket:
            raise ValueError(f"s3 URL missing bucket: {url!r}")
        return S3ProofStore(bucket=bucket, prefix=prefix)

    if scheme in {"postgres", "postgresql"}:
        # asyncpg accepts the URL verbatim
        return PostgresProofStore(dsn=url)

    raise ValueError(
        f"unknown proof store scheme {scheme!r} in URL {url!r}; "
        f"expected one of: fs://, file://, s3://, postgres://, postgresql://"
    )


__all__ = [
    "ProofStore",
    "FileSystemProofStore",
    "S3ProofStore",
    "PostgresProofStore",
    "proof_store_from_url",
]
