"""The ``carveout`` rule-pack backend (entry point ``regulog.rule_pack_backends``).

``regulog verify --rules-pack carveout:<pack-id>`` and
``POST /v1/verify {"rules_pack": "carveout:<pack-id>"}`` call
:func:`rule_pack` with ``<pack-id>``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from regulog_carveout._compat import CarveoutUnavailable, require_carveout
from regulog_carveout.mapping import CAVEAT


def _regulations(pack: Any) -> List[Dict[str, Any]]:
    """The provisions the pack's rules cite, with their verbatim text, as regulog regulations."""
    seen: List[str] = []
    for rule in pack.rules:
        for cid in rule.cites:
            if cid not in seen:
                seen.append(cid)
    corpus = pack.corpus_index
    out: List[Dict[str, Any]] = []
    for cid in seen:
        prov = corpus.get(cid) if corpus is not None else None
        out.append({
            "id": cid,
            "text": (prov.text if prov is not None and prov.store_text else "") or "",
            "source": prov.source if prov is not None else None,
            "sha256": prov.sha256 if prov is not None else None,
            "source_url": prov.source_url if prov is not None else None,
            "licence": prov.licence if prov is not None else None,
        })
    return out


def fact_schema(pack: Any) -> Dict[str, Dict[str, Any]]:
    """The facts a pack accepts (its own and its delegated packs'), from the pack object."""
    return {
        name: {"type": spec.type, "values": spec.values, "doc": spec.doc}
        for name, spec in sorted(pack.all_fact_specs().items())
    }


def rule_pack(pack_id: str) -> Dict[str, Any]:
    """Materialise ``carveout:<pack_id>`` for regulog's CLI and server.

    Raises :class:`~regulog_carveout.CarveoutUnavailable` (exit code 3 in the
    CLI) when carveout is not installed, ``KeyError`` for an unknown pack.
    """
    carveout = require_carveout()
    from regulog_carveout.proof import make_record
    from regulog_carveout.verifier import CarveoutVerifier, load_pack

    try:
        pack = load_pack(pack_id)
    except carveout.PackError as exc:
        raise KeyError(f"carveout pack {pack_id!r} not found: {exc}") from None
    digest = carveout.check(pack, {}, require_approved=True).pack_digest

    # By id, not by the loaded object, so proof records name the pack portably.
    def verifier_factory(**options: Any) -> CarveoutVerifier:
        return CarveoutVerifier(pack_id, **options)

    return {
        "id": f"carveout:{pack.pack}",
        "version": pack.version,
        "title": pack.title,
        "description": pack.description,
        "jurisdictions": list(pack.jurisdictions),
        "backend": "carveout",
        "rules_count": len(pack.rules),
        "digests": {"pack_digest": digest},
        "regulations": _regulations(pack),
        "facts": fact_schema(pack),
        "caveat": CAVEAT,
        "verifier": CarveoutVerifier(pack_id),
        "verifier_factory": verifier_factory,
        "make_record": make_record,
    }


def list_pack_ids() -> List[str]:
    """``carveout:<id>`` for every pack on carveout's search path ([] without carveout)."""
    try:
        carveout = require_carveout()
    except CarveoutUnavailable:
        return []
    return sorted(f"carveout:{Path(p).name}" for p in carveout.list_packs())


rule_pack.list_pack_ids = list_pack_ids  # type: ignore[attr-defined]

__all__ = ["fact_schema", "list_pack_ids", "rule_pack"]
