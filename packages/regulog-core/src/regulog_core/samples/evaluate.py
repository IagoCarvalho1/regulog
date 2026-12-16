"""Evaluate a request against a sample pack, write proof records, replay them.

Every function here runs offline with no API keys. The result is always a
:class:`regulog_core.ComplianceResult`, so the CLI, the server and the web UI
emit the same ``regulog.verdict/v1`` JSON shape.
"""

from __future__ import annotations

import asyncio
import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from regulog_core.backend import PythonDatalogBackend
from regulog_core.profile import ClientProfile, ComplianceResult
from regulog_core.provenance import content_hash_rule_pack, make_proof_record
from regulog_core.samples.packs import SamplePack, facts_dict, format_rule, get_pack
from regulog_core.verifier import ComplianceVerifier

#: ``inputs.kind`` of a proof record written by :func:`make_record`.
RECORD_KIND = "regulog.sample/v1"


def rule_pack_digest(pack: SamplePack) -> str:
    """SHA-256 over the pack's regulations and Datalog rules."""
    return content_hash_rule_pack(regulations=pack.regulations, rules=pack.rules or None)


def _proof_id() -> str:
    ts = datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S")
    return f"REGULOG-{ts}-{uuid.uuid4().hex[:8]}"


def _derivation(pack: SamplePack, proof_steps: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Derivation steps with the rule that fired, its regulation and its premises."""
    by_head = {r.head.predicate: r for r in pack.rules}
    out: List[Dict[str, Any]] = []
    for step in proof_steps:
        pred = str(step["derived"]).split("(", 1)[0]
        rule = by_head.get(pred)
        subst = dict(step.get("substitution") or {})
        premises: List[str] = []
        if rule is not None:
            for atom in rule.body:
                args = [subst.get(a, a) for a in atom.args]
                premises.append(f"{atom.predicate}({', '.join(args)})")
        args = str(step["derived"]).split("(", 1)[1].rsplit(")", 1)[0].replace('"', "")
        out.append({
            "derived": f"{pred}({args})",
            "rule": format_rule(rule) if rule is not None else str(step.get("rule", "")),
            "substitution": subst,
            "premises": premises,
            "regulation_ids": [rule.source] if rule is not None and rule.source else [],
        })
    return out


def _evaluate_dual(
    pack: SamplePack, text: str, profile: ClientProfile, stale_audit: bool,
) -> ComplianceResult:
    assert pack.extract_facts is not None and pack.audit is not None
    facts, gaps = pack.extract_facts(text, profile)

    backend = PythonDatalogBackend()
    backend.add_facts(facts)
    for rule in pack.rules:
        backend.add_rule(rule)
    proof = backend.run()

    source = {r.head.predicate: r.source for r in pack.rules}
    violations = []
    for v in sorted(proof.violations, key=lambda v: v["predicate"]):
        reg_id = source.get(v["predicate"], "")
        violations.append({**v, "regulation_ids": [reg_id] if reg_id else []})
    datalog_failed = sorted({rid for v in violations for rid in v["regulation_ids"]})

    trail, audit_failed = pack.audit(facts_dict(facts), profile, stale_audit)
    audit_failed = sorted(set(audit_failed))
    agree = datalog_failed == audit_failed

    if not agree:
        verdict, compliant = "refused", False
        trail = trail + [
            f"Engines disagree: Datalog found {datalog_failed or 'no violation'}, "
            f"the checklist found {audit_failed or 'no violation'}. Refusing to act."
        ]
    elif violations:
        verdict, compliant = "blocked", False
    elif gaps:
        verdict, compliant = "escalated", False
    else:
        verdict, compliant = "released", True

    return ComplianceResult(
        compliant=compliant,
        verdict=verdict,
        violations=violations,
        escalation_required=verdict == "escalated",
        escalation_reasons=gaps,
        regulations_cited=datalog_failed,
        regulations_considered=[r["id"] for r in pack.regulations],
        derivation_steps=_derivation(pack, proof.derivation_steps),
        audit_trail=trail,
        engines_run=["datalog", "audit-checklist"],
        engines_consistent=agree,
        proof_id=_proof_id(),
        profile_defaults=list(profile.defaulted),
    )


def _evaluate_verifier(
    pack: SamplePack,
    text: str,
    profile: ClientProfile,
    regulation_ids: Optional[List[str]],
    retrieved_ids: Optional[List[str]],
) -> ComplianceResult:
    regs = pack.regulations
    if regulation_ids is not None:
        wanted = set(regulation_ids)
        regs = [r for r in pack.regulations if r["id"] in wanted]
    result = _run_sync(
        ComplianceVerifier().verify(scenario=text, client_profile=profile, regulations=regs)
    )
    result.regulations_retrieved = list(retrieved_ids or [])
    result.audit_trail = [
        f"{len(regs)} of {len(pack.regulations)} regulations evaluated"
        + (" (the ones retrieval returned)" if retrieved_ids is not None else " (all of them)"),
        "Only the Datalog engine ran; there is no second encoding for this pack.",
    ] + [f"Escalation: {r}" for r in result.escalation_reasons]
    return result


def _run_sync(coro: Any) -> Any:
    """Run a coroutine to completion, also from inside a running event loop."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    import concurrent.futures

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result()


def evaluate(
    pack_id: str,
    text: str,
    client_profile: Optional[ClientProfile] = None,
    *,
    stale_audit: bool = False,
    regulation_ids: Optional[List[str]] = None,
    retrieved_ids: Optional[List[str]] = None,
) -> ComplianceResult:
    """Check ``text`` (a draft promotion, recommendation or agent action) against a pack.

    ``stale_audit`` swaps in an older version of the audit checklist (it lacks
    the incentive question) to show what happens when the engines disagree.
    ``regulation_ids`` restricts the ``fca-conduct`` pack to the rules retrieval
    returned; ``retrieved_ids`` is recorded in the result.
    """
    pack = get_pack(pack_id)
    profile = client_profile or ClientProfile()
    if pack.engine == "verifier":
        return _evaluate_verifier(pack, text, profile, regulation_ids, retrieved_ids)
    return _evaluate_dual(pack, text, profile, stale_audit)


def make_record(
    pack_id: str,
    text: str,
    client_profile: ClientProfile,
    result: ComplianceResult,
    *,
    stale_audit: bool = False,
    regulation_ids: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """A replayable proof record for a sample-pack verdict."""
    pack = get_pack(pack_id)
    return make_proof_record(
        inputs={
            "kind": RECORD_KIND,
            "pack_id": pack_id,
            "text": text,
            "client_profile": client_profile.supplied(),
            "stale_audit": stale_audit,
            "regulation_ids": regulation_ids,
            "retrieved_ids": result.regulations_retrieved or None,
        },
        verdict=result.to_dict(),
        rule_pack_digests={pack_id: rule_pack_digest(pack)},
        proof_id=result.proof_id,
    )


#: Verdict fields that must match for a replay to count as reproduced.
REPLAY_FIELDS = ("verdict", "compliant", "violations", "regulations_cited",
                 "engines_consistent", "escalation_reasons")


def replay(record: Dict[str, Any]) -> Dict[str, Any]:
    """Re-run a sample-pack proof record and compare it with what was stored.

    Returns ``{reproduced, digests_match, verdict_matches, differences,
    recomputed}``. ``digests_match`` is ``False`` if the pack's rules changed
    since the record was written.
    """
    inputs = record.get("inputs") or {}
    if inputs.get("kind") != RECORD_KIND:
        raise ValueError("not a sample-pack proof record")
    pack_id = str(inputs["pack_id"])
    pack = get_pack(pack_id)
    profile = ClientProfile(**(inputs.get("client_profile") or {}))
    recomputed = evaluate(
        pack_id,
        str(inputs.get("text") or ""),
        profile,
        stale_audit=bool(inputs.get("stale_audit")),
        regulation_ids=inputs.get("regulation_ids"),
        retrieved_ids=inputs.get("retrieved_ids"),
    ).to_dict()
    stored = record.get("verdict") or {}
    differences = [k for k in REPLAY_FIELDS if stored.get(k) != recomputed.get(k)]
    digest_now = rule_pack_digest(pack)
    digests_match = (record.get("rule_pack_digests") or {}).get(pack_id) == digest_now
    return {
        "proof_id": record.get("proof_id"),
        "reproduced": digests_match and not differences,
        "digests_match": digests_match,
        "verdict_matches": not differences,
        "differences": differences,
        "rule_pack_sha256": digest_now,
        "stored": {k: stored.get(k) for k in REPLAY_FIELDS},
        "recomputed": recomputed,
    }


__all__ = [
    "RECORD_KIND",
    "REPLAY_FIELDS",
    "evaluate",
    "make_record",
    "replay",
    "rule_pack_digest",
]
