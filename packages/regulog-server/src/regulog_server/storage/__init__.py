"""Pluggable persistence backends for proof records.

Three implementations ship out of the box, all conforming to the
:class:`ProofStore` ABC declared in :mod:`regulog_server.storage.proofs`:

* ``FileSystemProofStore`` — always available; backs ``fs://`` URLs.
* ``S3ProofStore`` — opt-in via the ``[s3]`` extras; backs ``s3://`` URLs.
* ``PostgresProofStore`` — opt-in via the ``[postgres]`` extras; backs
  ``postgres://`` and ``postgresql://`` URLs.

Use :func:`proof_store_from_url` to materialise the right implementation from
a configured URL — this is what the FastAPI app factory does at boot.
"""

from __future__ import annotations

from regulog_server.storage.proofs import (
    FileSystemProofStore,
    PostgresProofStore,
    ProofStore,
    S3ProofStore,
    proof_store_from_url,
)

__all__ = [
    "ProofStore",
    "FileSystemProofStore",
    "S3ProofStore",
    "PostgresProofStore",
    "proof_store_from_url",
]
