"""Illustrative sample rule packs, scenarios and the capability tour.

Used by ``regulog demo``, ``regulog samples``, ``regulog verify --sample`` and
the local web UI (``regulog ui``). Everything here runs offline with no API key.

The rules are illustrative paraphrases written for this repository, not
regulatory text and not legal advice (see :data:`DISCLAIMER`).
"""

from __future__ import annotations

from regulog_core.samples.evaluate import (
    RECORD_KIND,
    evaluate,
    make_record,
    replay,
    rule_pack_digest,
)
from regulog_core.samples.packs import (
    DISCLAIMER,
    SamplePack,
    format_rule,
    get_pack,
    list_packs,
)
from regulog_core.samples.scenarios import Scenario, get_scenario, list_scenarios


def pack_summary(pack: SamplePack, *, with_rules: bool = False) -> dict:
    """JSON-ready description of a pack, optionally with its rules."""
    out = {
        "id": pack.id,
        "title": pack.title,
        "summary": pack.summary,
        "input_label": pack.input_label,
        "engines": ["datalog", "audit-checklist"] if pack.engine == "dual" else ["datalog"],
        "rules_count": len(pack.regulations),
        "rule_pack_sha256": rule_pack_digest(pack),
        "disclaimer": pack.disclaimer,
    }
    if with_rules:
        encodings = {r.source: format_rule(r) for r in pack.rules}
        out["regulations"] = [
            {**reg, "datalog": encodings.get(reg["id"])} for reg in pack.regulations
        ]
    return out


__all__ = [
    "DISCLAIMER",
    "RECORD_KIND",
    "SamplePack",
    "Scenario",
    "evaluate",
    "format_rule",
    "get_pack",
    "get_scenario",
    "list_packs",
    "list_scenarios",
    "make_record",
    "pack_summary",
    "replay",
    "rule_pack_digest",
]
