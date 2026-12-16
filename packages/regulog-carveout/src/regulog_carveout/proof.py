"""Proof records for carveout-backed verdicts, and their replay.

A record keeps everything needed to re-run the check: the pack, the text, the
supplied client-profile fields, the supplied facts with their sources, the
extracted facts with their extractor and evidence, and ``require_approved``.
Its verdict holds the full carveout decision record.

:func:`replay` re-runs carveout and reports whether it reproduces the same
``decision_id`` (carveout's sha256 of the canonical decision: same pack
digest, engine version and facts give the same id). Deterministic extractors
are re-run, so a change in extraction shows up too; facts from a
non-deterministic extractor (the LLM one) are taken from the record.
"""

from __future__ import annotations

from typing import Any, Dict, List

from regulog_core import ClientProfile, make_proof_record

from regulog_carveout._compat import require_carveout
from regulog_carveout.extractors import UKPromotionExtractor
from regulog_carveout.facts import ExtractedFact
from regulog_carveout.mapping import CarveoutComplianceResult
from regulog_carveout.verifier import CarveoutVerifier, load_pack

#: ``inputs.kind`` of a carveout-backed proof record.
RECORD_KIND = "regulog.carveout/v1"

#: Deterministic extractors replay can re-run, by name.
REPLAYABLE_EXTRACTORS = {UKPromotionExtractor.name: UKPromotionExtractor}


def make_record(result: CarveoutComplianceResult, *, regulog_version: str = "0.3.0",
                scenario: Any = None) -> Dict[str, Any]:
    """A replayable regulog proof record for a carveout-backed result."""
    block = result.carveout or {}
    inputs = {"kind": RECORD_KIND, **(block.get("inputs") or {})}
    if scenario is not None:
        inputs["scenario"] = scenario
    digests = {}
    if block.get("pack_digest"):
        digests[f"carveout:{block['pack']}"] = block["pack_digest"]
    return make_proof_record(
        inputs=inputs,
        verdict=result.to_dict(),
        rule_pack_digests=digests,
        regulog_version=regulog_version,
        proof_id=result.proof_id,
    )


def is_carveout_record(record: Any) -> bool:
    return isinstance(record, dict) and (record.get("inputs") or {}).get("kind") == RECORD_KIND


def replay(record: Dict[str, Any]) -> Dict[str, Any]:
    """Re-run a carveout-backed proof record.

    Returns ``{proof_id, reproduced, decision_id_matches, record_intact,
    digests_match, facts_match, stored, replayed, ...}``. ``reproduced`` is
    true when the stored carveout decision is intact (its ``decision_id``
    still hashes from its content), re-running gives the same
    ``decision_id``, and the regulog verdict is the same.
    """
    carveout = require_carveout()
    if not is_carveout_record(record):
        raise ValueError("not a carveout-backed proof record")
    inputs = record["inputs"]
    stored = record.get("verdict") or {}
    stored_block = stored.get("carveout") or {}
    stored_decision = stored_block.get("decision") or {}

    pack = load_pack(inputs.get("pack_dir") or inputs["pack"])
    names: List[str] = list(inputs.get("extractors") or [])
    rerun = [REPLAYABLE_EXTRACTORS[n]() for n in names if n in REPLAYABLE_EXTRACTORS]
    stored_extracted = [ExtractedFact(e["name"], e["value"], e["evidence"], e["extractor"])
                        for e in inputs.get("extracted") or []]
    # Facts from extractors replay cannot re-run (LLM) come from the record.
    kept = [e for e in stored_extracted if e.extractor not in REPLAYABLE_EXTRACTORS]

    verifier = CarveoutVerifier(pack, extractors=rerun,
                                require_approved=bool(inputs.get("require_approved", True)))
    profile_data = inputs.get("client_profile")
    profile = ClientProfile(**profile_data) if isinstance(profile_data, dict) else None
    supplied = [(str(src), facts) for src, facts in inputs.get("supplied") or []]
    if kept:
        override = kept + [e for e in _rerun(rerun, pack, inputs.get("text") or "", profile)]
        book, decision, new_inputs = verifier.decide(pack, inputs.get("text") or "", profile,
                                                     supplied, extracted_override=override)
    else:
        book, decision, new_inputs = verifier.decide(pack, inputs.get("text") or "", profile,
                                                     supplied)

    record_intact = bool(stored_decision) and carveout.verify_record(stored_decision)
    decision_id_matches = decision.decision_id == stored_block.get("decision_id")
    digests_match = decision.pack_digest == stored_block.get("pack_digest")
    facts_match = new_inputs["facts"] == inputs.get("facts")
    from regulog_carveout.mapping import map_decision

    replayed = map_decision(pack, decision, book, proof_id=str(record.get("proof_id")),
                            carveout_version=carveout.__version__)
    verdict_matches = replayed.verdict == stored.get("verdict")
    differences = [k for k, ok in (("decision_id", decision_id_matches),
                                   ("record_integrity", record_intact),
                                   ("pack_digest", digests_match),
                                   ("facts", facts_match),
                                   ("verdict", verdict_matches)) if not ok]
    return {
        "proof_id": record.get("proof_id"),
        "reproduced": not differences,
        "decision_id_matches": decision_id_matches,
        "record_intact": record_intact,
        "digests_match": digests_match,
        "facts_match": facts_match,
        "verdict_matches": verdict_matches,
        "differences": differences,
        "stored": {"verdict": stored.get("verdict"),
                   "carveout_verdict": stored_block.get("verdict"),
                   "decision_id": stored_block.get("decision_id"),
                   "pack_digest": stored_block.get("pack_digest")},
        "result": replayed,
        "replayed": {"verdict": replayed.verdict,
                     "carveout_verdict": decision.verdict.value,
                     "decision_id": decision.decision_id,
                     "pack_digest": decision.pack_digest},
    }


def _rerun(extractors: List[Any], pack: Any, text: str, profile: Any) -> List[ExtractedFact]:
    out: List[ExtractedFact] = []
    specs = pack.all_fact_specs()
    for ex in extractors:
        if ex.supports(pack.pack):
            out.extend(ex.extract(text, profile, specs))
    return out


__all__ = ["RECORD_KIND", "is_carveout_record", "make_record", "replay"]
