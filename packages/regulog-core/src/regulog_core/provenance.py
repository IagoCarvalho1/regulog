"""Rule-pack content hashing + replayable proof artifacts.

Production deployments need to answer two questions a year after the fact:

1. **Which rule pack was in force when this verdict was emitted?**
   Solved by content-hashing every rule pack into a stable digest and
   embedding the digest in every proof.

2. **Can we reproduce the verdict from the original inputs?**
   Solved by serialising the inputs and verdict as JSON, then re-evaluating
   on demand and asserting the new verdict matches.

This module provides domain-agnostic primitives that any regulog user can
build on. Domain packs can extend them, for example to add
multi-jurisdiction structure on top.
"""

from __future__ import annotations

import hashlib
import json
import uuid
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Dict, Iterable, Sequence

from regulog_core.types import Rule


# ---------------------------------------------------------------------------
# Hashing
# ---------------------------------------------------------------------------

def content_hash_rule_pack(
    *,
    regulations: Sequence[Dict[str, Any]],
    rules: Iterable[Rule] | None = None,
) -> str:
    """Stable SHA-256 digest over (regulation corpus + encoded clauses).

    Either component on its own is insufficient: changing a rule encoding
    without changing the regulation text should produce a new digest, and
    vice versa. The digest is what every emitted proof should embed so a
    replay can detect drift.
    """
    h = hashlib.sha256()
    h.update(json.dumps(list(regulations), sort_keys=True, ensure_ascii=False).encode("utf-8"))
    h.update(b"|")
    if rules is not None:
        encoded = [
            {
                "head": [r.head.predicate, list(r.head.args)],
                "body": [[a.predicate, list(a.args)] for a in r.body],
                "source": r.source,
            }
            for r in rules
        ]
        h.update(json.dumps(encoded, sort_keys=True, ensure_ascii=False).encode("utf-8"))
    return h.hexdigest()


# ---------------------------------------------------------------------------
# Serialisation helpers
# ---------------------------------------------------------------------------

def to_jsonable(obj: Any) -> Any:
    """Recursively convert dataclasses, datetimes, enums and nested containers
    into JSON-safe data."""
    if obj is None or isinstance(obj, (bool, int, float, str)):
        return obj
    if isinstance(obj, datetime):
        if obj.tzinfo is None:
            return obj.replace(tzinfo=timezone.utc).isoformat()
        return obj.astimezone(timezone.utc).isoformat()
    if isinstance(obj, (list, tuple, set, frozenset)):
        return [to_jsonable(x) for x in obj]
    if isinstance(obj, dict):
        return {str(k): to_jsonable(v) for k, v in obj.items()}
    if isinstance(obj, Enum):
        return obj.value
    if is_dataclass(obj):
        return to_jsonable(asdict(obj))
    return str(obj)


# ---------------------------------------------------------------------------
# Proof records
# ---------------------------------------------------------------------------

def new_proof_id(prefix: str = "REGULOG") -> str:
    """A new content-addressable proof identifier with timestamp + uuid suffix."""
    ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return f"{prefix}-{ts}-{uuid.uuid4().hex[:8]}"


def make_proof_record(
    *,
    inputs: Dict[str, Any],
    verdict: Dict[str, Any],
    rule_pack_digests: Dict[str, str],
    regulog_version: str = "0.3.0",
    proof_id: str | None = None,
) -> Dict[str, Any]:
    """Build a self-contained, JSON-serialisable proof record.

    ``inputs`` is the application-specific input payload (typically the
    promotion + client + investment for the FCA crypto pack, or whatever
    fingerprint your domain settles on). ``verdict`` is the per-regime
    breakdown including violations, citations and derivation steps.
    ``rule_pack_digests`` keys digests by an identifier you choose
    (jurisdiction code, pack name, etc.).
    """
    return {
        "proof_id": proof_id or new_proof_id(),
        "regulog_version": regulog_version,
        "evaluated_at": datetime.now(timezone.utc).isoformat(),
        "inputs": to_jsonable(inputs),
        "verdict": to_jsonable(verdict),
        "rule_pack_digests": dict(rule_pack_digests),
    }


def write_proof(record: Dict[str, Any], directory: Path | str) -> Path:
    """Persist a proof record as ``<proof_id>.json`` in ``directory``."""
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f"{record['proof_id']}.json"
    path.write_text(json.dumps(record, indent=2, sort_keys=False))
    return path


def read_proof(path: Path | str) -> Dict[str, Any]:
    """Read a proof record from disk."""
    return json.loads(Path(path).read_text())


__all__ = [
    "content_hash_rule_pack",
    "to_jsonable",
    "new_proof_id",
    "make_proof_record",
    "write_proof",
    "read_proof",
]
