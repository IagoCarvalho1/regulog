"""Illustrative sample rule packs used by ``regulog demo``, ``regulog ui`` and tests.

IMPORTANT: every rule here is an illustrative paraphrase written for this
repository. None is verbatim regulatory text, none has been reviewed by a
regulator or a compliance professional, and the thresholds are choices made
for the demo. Do not rely on them. They exist to show how regulog works.

Each pack bundles:

* ``regulations``: ``{id, title, text, source}`` records, the human-readable
  side that verdicts cite;
* ``rules``: the Datalog encoding (``Rule`` objects whose ``source`` is a
  regulation ID), evaluated by :class:`regulog_core.PythonDatalogBackend`;
* ``extract_facts``: how facts are read from a request (a keyword heuristic,
  stated as such);
* ``audit``: an independently written plain-Python checklist that produces the
  human-readable audit trail. A request is released only when the Datalog
  engine and the checklist agree.

The ``fca-conduct`` pack is different: it is the ten-rule sample corpus used
with :class:`regulog_core.ComplianceVerifier` and retrieval, to show the
fail-closed behaviour when retrieval misses a rule.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

from regulog_core.profile import ClientProfile
from regulog_core.types import Fact, Rule

DATA_DIR = Path(__file__).resolve().parent / "data"

DISCLAIMER = (
    "Illustrative paraphrases written for this demo, not regulatory text and not "
    "legal advice. Not reviewed by a regulator or a compliance professional."
)

# The audit checklist returns (trail lines, IDs of the regulations it found breached).
AuditFn = Callable[[Dict[str, str], ClientProfile, bool], Tuple[List[str], List[str]]]
# Fact extraction returns (facts, coverage gaps); a gap escalates the request.
ExtractFn = Callable[[str, ClientProfile], Tuple[List[Fact], List[str]]]


@dataclass
class SamplePack:
    id: str
    title: str
    summary: str
    input_label: str
    regulations: List[Dict[str, str]]
    rules: List[Rule] = field(default_factory=list)
    extract_facts: Optional[ExtractFn] = None
    audit: Optional[AuditFn] = None
    engine: str = "dual"  # "dual" (Datalog + checklist) or "verifier"
    disclaimer: str = DISCLAIMER

    def regulation(self, reg_id: str) -> Dict[str, str]:
        for r in self.regulations:
            if r["id"] == reg_id:
                return r
        raise KeyError(reg_id)


def _words(text: str) -> str:
    return " " + re.sub(r"[^a-z0-9£%' ]+", " ", text.lower().replace("’", "'")) + " "


def _has_any(text: str, terms: Tuple[str, ...]) -> bool:
    return any(f" {t} " in text for t in terms)


def _facts_dict(facts: List[Fact]) -> Dict[str, str]:
    """Single-valued view of ``pred(ENTITY, value)`` facts for the checklists."""
    return {f.predicate: f.args[-1] for f in facts}


# ---------------------------------------------------------------------------
# Pack 1: cryptoasset financial promotions (the promotion gate)
# ---------------------------------------------------------------------------

RISK_WARNING = "don't invest unless you're prepared to lose all the money you invest"
CRYPTO_TERMS = ("bitcoin", "ethereum", "crypto", "cryptoasset", "cryptoassets", "token",
                "tokens", "btc", "eth", "stablecoin")
INCENTIVE_TERMS = ("bonus", "refer a friend", "refer-a-friend", "cashback", "free £",
                   "reward", "free shares")

CRYPTO_REGS = [
    {
        "id": "FCA-COBS-4.12A/risk-warning",
        "title": "Prescribed risk warning",
        "source": "FCA COBS 4.12A (cryptoasset promotions), paraphrased",
        "text": (
            "A financial promotion of a qualifying cryptoasset to a retail client "
            "must carry the prescribed risk warning."
        ),
    },
    {
        "id": "FCA-COBS-4.12A/no-incentives",
        "title": "No incentives to invest",
        "source": "FCA COBS 4.12A (cryptoasset promotions), paraphrased",
        "text": (
            "A financial promotion of a qualifying cryptoasset to a retail client "
            "must not offer an incentive to invest, such as a bonus or a "
            "refer-a-friend reward."
        ),
    },
]

CRYPTO_RULES = [
    Rule(
        head=Fact("violation_missing_risk_warning", ("P",)),
        body=[
            Fact("promotes", ("P", "cryptoasset")),
            Fact("audience", ("P", "retail")),
            Fact("risk_warning", ("P", "absent")),
        ],
        source="FCA-COBS-4.12A/risk-warning",
    ),
    Rule(
        head=Fact("violation_incentive_to_invest", ("P",)),
        body=[
            Fact("promotes", ("P", "cryptoasset")),
            Fact("audience", ("P", "retail")),
            Fact("offers_incentive", ("P", "yes")),
        ],
        source="FCA-COBS-4.12A/no-incentives",
    ),
]


def _crypto_facts(text: str, profile: ClientProfile) -> Tuple[List[Fact], List[str]]:
    t = _words(text)
    raw = text.lower().replace("’", "'")
    audience = "retail" if profile.is_retail else "professional"
    facts = [Fact("audience", ("DRAFT", audience))]
    gaps: List[str] = []
    if _has_any(t, CRYPTO_TERMS):
        facts.append(Fact("promotes", ("DRAFT", "cryptoasset")))
    else:
        gaps.append(
            "the draft does not promote a cryptoasset, and this rule pack only covers "
            "cryptoasset promotions"
        )
    facts.append(Fact("risk_warning", ("DRAFT", "present" if RISK_WARNING in raw else "absent")))
    incentive = any(term in raw for term in INCENTIVE_TERMS)
    facts.append(Fact("offers_incentive", ("DRAFT", "yes" if incentive else "no")))
    return facts, gaps


def _crypto_audit(
    f: Dict[str, str], profile: ClientProfile, stale: bool,
) -> Tuple[List[str], List[str]]:
    trail: List[str] = []
    failed: List[str] = []
    is_crypto = f.get("promotes") == "cryptoasset"
    retail = f.get("audience") == "retail"
    trail.append(f"Is this a cryptoasset promotion? {'yes' if is_crypto else 'no'}")
    trail.append(f"Is the audience retail? {'yes' if retail else 'no'}")
    if is_crypto and retail:
        ok = f.get("risk_warning") == "present"
        trail.append(f"Prescribed risk warning present? {'yes' if ok else 'NO'}")
        if not ok:
            failed.append("FCA-COBS-4.12A/risk-warning")
        if stale:
            trail.append("(checklist v0: the incentive question had not been added yet)")
        else:
            inc = f.get("offers_incentive") == "yes"
            trail.append(f"Incentive to invest offered? {'YES' if inc else 'no'}")
            if inc:
                failed.append("FCA-COBS-4.12A/no-incentives")
    else:
        trail.append("Cryptoasset retail promotion rules not engaged.")
    return trail, failed


# ---------------------------------------------------------------------------
# Pack 2: suitability and appropriateness of a recommendation
# ---------------------------------------------------------------------------

HIGH_RISK_TERMS = ("bitcoin", "crypto", "ethereum", "cryptoasset", "cfd", "cfds",
                   "spread bet", "leveraged", "options", "futures")
MEDIUM_RISK_TERMS = ("equity fund", "index fund", "shares", "equities", "stocks", "etf")
LOW_RISK_TERMS = ("gilts", "gilt", "government bond", "bond fund", "bonds", "cash isa",
                  "money market")

SUITABILITY_REGS = [
    {
        "id": "FCA-COBS-10.2.1R/appropriateness",
        "title": "Knowledge and experience",
        "source": "FCA COBS 10.2.1R (appropriateness), paraphrased",
        "text": (
            "Before arranging a complex or high-risk product for a client, the firm "
            "must be satisfied that the client has the knowledge and experience to "
            "understand the risks involved."
        ),
    },
    {
        "id": "FCA-COBS-9.2.1R/risk-profile",
        "title": "Attitude to risk",
        "source": "FCA COBS 9.2.1R (suitability), paraphrased",
        "text": (
            "A personal recommendation must be suitable for the client, including "
            "being consistent with the client's attitude to risk."
        ),
    },
    {
        "id": "FCA-COBS-9.2.2R/financial-situation",
        "title": "Ability to bear losses",
        "source": "FCA COBS 9.2.2R (suitability information), paraphrased",
        "text": (
            "The firm must be satisfied that the client can financially bear the "
            "investment risks of the recommendation. (Demo threshold: a high-risk "
            "investment of more than half the client's liquid assets fails.)"
        ),
    },
]

SUITABILITY_RULES = [
    Rule(
        head=Fact("violation_inappropriate", ("C",)),
        body=[
            Fact("product_risk", ("C", "high")),
            Fact("client_knowledge", ("C", "low")),
        ],
        source="FCA-COBS-10.2.1R/appropriateness",
    ),
    Rule(
        head=Fact("violation_risk_mismatch", ("C",)),
        body=[
            Fact("product_risk", ("C", "high")),
            Fact("risk_tolerance", ("C", "low")),
        ],
        source="FCA-COBS-9.2.1R/risk-profile",
    ),
    Rule(
        head=Fact("violation_cannot_bear_loss", ("C",)),
        body=[
            Fact("product_risk", ("C", "high")),
            Fact("share_of_liquid_assets", ("C", "over_half")),
        ],
        source="FCA-COBS-9.2.2R/financial-situation",
    ),
]


def parse_amount(text: str) -> Optional[int]:
    """Amount in the request: "£50,000", "50000 GBP", "£20k" or "20 thousand"."""
    m = re.search(r"£\s*([\d,]+(?:\.\d+)?)\s*(k|m)?\b", text, re.I)
    if not m:
        m = re.search(r"\b([\d,]+(?:\.\d+)?)\s*(k|m)?\s*(?:gbp|pounds)\b", text, re.I)
    if m:
        value = float(m.group(1).replace(",", ""))
        unit = (m.group(2) or "").lower()
        return int(value * (1000 if unit == "k" else 1_000_000 if unit == "m" else 1))
    m = re.search(r"\b(\d+)\s*thousand\b", text, re.I)
    if m:
        return int(m.group(1)) * 1000
    return None


def _product_risk(text: str) -> Optional[str]:
    t = _words(text)
    if _has_any(t, HIGH_RISK_TERMS):
        return "high"
    if _has_any(t, MEDIUM_RISK_TERMS):
        return "medium"
    if _has_any(t, LOW_RISK_TERMS):
        return "low"
    return None


def _suitability_facts(text: str, profile: ClientProfile) -> Tuple[List[Fact], List[str]]:
    gaps: List[str] = []
    facts: List[Fact] = []
    risk = _product_risk(text)
    if risk is None:
        gaps.append("the product in the request was not recognised, so no rule could apply")
    else:
        facts.append(Fact("product_risk", ("CLIENT", risk)))
    facts.append(Fact("client_knowledge", ("CLIENT", "low" if profile.knowledge_score <= 2
                                           else "adequate")))
    facts.append(Fact("risk_tolerance", ("CLIENT", profile.risk_tolerance)))
    if risk == "high":
        # A default is not evidence (issue #52): a high-risk check that rests on a
        # field the caller did not supply escalates.
        for name in ("knowledge_score", "risk_tolerance"):
            if name in profile.defaulted:
                gaps.append(f"client profile field '{name}' was not supplied, so the "
                            "suitability rules that depend on it could not be checked")
    amount = parse_amount(text)
    # Datalog here has no arithmetic, so the threshold is computed by the caller
    # and passed in as a derived boolean fact.
    if amount is not None and profile.liquid_assets > 0:
        share = "over_half" if amount > profile.liquid_assets / 2 else "at_most_half"
        facts.append(Fact("share_of_liquid_assets", ("CLIENT", share)))
    elif risk == "high":
        gaps.append(
            "the amount or the client's liquid assets is missing, so the ability to "
            "bear losses could not be checked"
        )
    return facts, gaps


def _suitability_audit(
    f: Dict[str, str], profile: ClientProfile, stale: bool,
) -> Tuple[List[str], List[str]]:
    trail: List[str] = []
    failed: List[str] = []
    risk = f.get("product_risk", "unknown")
    trail.append(f"Product risk class: {risk}")
    if risk != "high":
        trail.append("High-risk product rules not engaged.")
        return trail, failed
    knowledge_ok = profile.knowledge_score > 2
    trail.append(f"Knowledge score {profile.knowledge_score}/5 adequate for a high-risk "
                 f"product (needs 3+)? {'yes' if knowledge_ok else 'NO'}")
    if not knowledge_ok:
        failed.append("FCA-COBS-10.2.1R/appropriateness")
    risk_ok = profile.risk_tolerance != "low"
    trail.append(f"Attitude to risk '{profile.risk_tolerance}' compatible with a high-risk "
                 f"product? {'yes' if risk_ok else 'NO'}")
    if not risk_ok:
        failed.append("FCA-COBS-9.2.1R/risk-profile")
    share = f.get("share_of_liquid_assets")
    if share is not None:
        bear = share != "over_half"
        trail.append(f"Investment at most half of liquid assets "
                     f"(£{profile.liquid_assets:,})? {'yes' if bear else 'NO'}")
        if not bear:
            failed.append("FCA-COBS-9.2.2R/financial-situation")
    return trail, failed


# ---------------------------------------------------------------------------
# Pack 3: the ten-rule FCA conduct sample (ComplianceVerifier + retrieval)
# ---------------------------------------------------------------------------


def _fca_conduct_regs() -> List[Dict[str, str]]:
    return json.loads((DATA_DIR / "fca_conduct_sample.json").read_text(encoding="utf-8"))


PACKS: Dict[str, SamplePack] = {}


def _register(pack: SamplePack) -> None:
    PACKS[pack.id] = pack


_register(SamplePack(
    id="crypto-promotions",
    title="Cryptoasset financial promotions",
    summary=(
        "Two rules paraphrasing FCA COBS 4.12A: a retail cryptoasset promotion must "
        "carry the prescribed risk warning and must not offer an incentive to invest. "
        "Checked by a Datalog engine and an independent audit checklist."
    ),
    input_label="Draft promotion",
    regulations=CRYPTO_REGS,
    rules=CRYPTO_RULES,
    extract_facts=_crypto_facts,
    audit=_crypto_audit,
))

_register(SamplePack(
    id="suitability",
    title="Suitability of a recommendation",
    summary=(
        "Three rules paraphrasing FCA COBS 9.2 and 10.2: knowledge and experience, "
        "attitude to risk, and ability to bear losses for a high-risk product. "
        "Checked by a Datalog engine and an independent audit checklist."
    ),
    input_label="Recommendation or agent action",
    regulations=SUITABILITY_REGS,
    rules=SUITABILITY_RULES,
    extract_facts=_suitability_facts,
    audit=_suitability_audit,
))

_register(SamplePack(
    id="fca-conduct",
    title="FCA conduct sample (ten rules, with retrieval)",
    summary=(
        "Ten short paraphrases of FCA conduct rules, checked by the built-in "
        "ComplianceVerifier against the rules retrieval returns. Shows that a "
        "retrieval miss escalates instead of releasing."
    ),
    input_label="Client request",
    regulations=_fca_conduct_regs(),
    engine="verifier",
))


def list_packs() -> List[SamplePack]:
    return list(PACKS.values())


def get_pack(pack_id: str) -> SamplePack:
    try:
        return PACKS[pack_id]
    except KeyError:
        raise KeyError(
            f"unknown sample pack {pack_id!r}; available: {', '.join(PACKS)}"
        ) from None


def format_rule(rule: Rule) -> str:
    """Datalog text for a rule: ``head(X) :- a(X, "c"), b(X).``"""

    def atom(f: Fact) -> str:
        args = ", ".join(a if a[:1].isupper() else f'"{a}"' for a in f.args)
        return f"{f.predicate}({args})"

    return f"{atom(rule.head)} :- {', '.join(atom(b) for b in rule.body)}."


def facts_dict(facts: List[Fact]) -> Dict[str, str]:
    return _facts_dict(facts)


__all__ = [
    "DISCLAIMER",
    "PACKS",
    "SamplePack",
    "format_rule",
    "facts_dict",
    "get_pack",
    "list_packs",
    "parse_amount",
]
