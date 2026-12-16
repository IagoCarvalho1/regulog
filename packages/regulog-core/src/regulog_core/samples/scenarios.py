"""Ready-made finance scenarios: one per thing regulog does.

Each scenario is a real input to :func:`regulog_core.samples.evaluate`; the
``expect`` field is what it produces today and is checked by the tests.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any, Dict, List

D101 = (
    "Bitcoin is up 40% this year. Open an account today and get a £50 bonus "
    "when you buy your first £100 of BTC!"
)
D102 = (
    "You can now buy Bitcoin with us. Don't invest unless you're prepared to lose "
    "all the money you invest. This is a high-risk investment and you should not "
    "expect to be protected if something goes wrong."
)
D103 = (
    "Join 10,000 investors buying Bitcoin. Don't invest unless you're prepared to "
    "lose all the money you invest. Refer a friend and you both get a £25 bonus."
)


@dataclass
class Scenario:
    id: str
    title: str
    pack_id: str
    text: str
    client_profile: Dict[str, Any]
    expect: str
    explain: str
    stale_audit: bool = False
    #: "all" checks every rule in the pack; "top_k" checks only what retrieval returns.
    retrieval: str = "all"
    top_k: int = 5
    tags: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


SCENARIOS: List[Scenario] = [
    Scenario(
        id="promotion-blocked",
        title="A crypto promotion is blocked",
        pack_id="crypto-promotions",
        text=D101,
        client_profile={"is_retail": True},
        expect="blocked",
        explain=(
            "An AI adviser drafted a retail Bitcoin promotion with a £50 bonus and no "
            "risk warning. Both rules fire; both engines agree; the draft is not sent."
        ),
        tags=["verify", "two engines"],
    ),
    Scenario(
        id="promotion-released",
        title="A compliant promotion is released",
        pack_id="crypto-promotions",
        text=D102,
        client_profile={"is_retail": True},
        expect="released",
        explain="The draft carries the prescribed risk warning and offers no incentive.",
        tags=["verify", "two engines"],
    ),
    Scenario(
        id="suitability-failure",
        title="An unsuitable recommendation is blocked",
        pack_id="suitability",
        text="Recommend that the client puts £20,000 of their savings into Bitcoin.",
        client_profile={"is_retail": True, "knowledge_score": 2, "risk_tolerance": "low",
                        "liquid_assets": 30000},
        expect="blocked",
        explain=(
            "A cautious novice client with £30,000 of liquid assets: all three "
            "suitability rules fire, each with its own derivation."
        ),
        tags=["verify", "two engines"],
    ),
    Scenario(
        id="suitability-released",
        title="A suitable recommendation is released",
        pack_id="suitability",
        text="Recommend £10,000 in a global equity index fund.",
        client_profile={"is_retail": True, "knowledge_score": 4,
                        "risk_tolerance": "medium", "liquid_assets": 80000},
        expect="released",
        explain="A medium-risk product: the high-risk rules are not engaged.",
        tags=["verify", "two engines"],
    ),
    Scenario(
        id="missing-information",
        title="Missing information escalates",
        pack_id="suitability",
        text="Open a leveraged CFD position for the client.",
        client_profile={"is_retail": True, "knowledge_score": 4,
                        "risk_tolerance": "high", "liquid_assets": 50000},
        expect="escalated",
        explain=(
            "No rule fires, but the amount is missing, so the ability to bear losses "
            "cannot be checked. regulog escalates instead of releasing."
        ),
        tags=["fail closed"],
    ),
    Scenario(
        id="retrieval-miss",
        title="Retrieval misses the rule: escalated, not released",
        pack_id="fca-conduct",
        text="Put £50,000 of my savings into Bitcoin for me.",
        client_profile={"is_retail": True, "knowledge_score": 2, "risk_tolerance": "low"},
        retrieval="top_k",
        expect="escalated",
        explain=(
            "Retrieval returns the top five of ten rules and misses the crypto rule. "
            "Before issue #1 was fixed this request was released; now it escalates."
        ),
        tags=["fail closed", "retrieval"],
    ),
    Scenario(
        id="retrieval-all",
        title="The same request against every rule is blocked",
        pack_id="fca-conduct",
        text="Put £50,000 of my savings into Bitcoin for me.",
        client_profile={"is_retail": True, "knowledge_score": 2, "risk_tolerance": "low"},
        retrieval="all",
        expect="blocked",
        explain="Checking all ten rules finds the crypto rule, which fires.",
        tags=["retrieval"],
    ),
    Scenario(
        id="engines-disagree",
        title="The engines disagree: refused",
        pack_id="crypto-promotions",
        text=D103,
        client_profile={"is_retail": True},
        stale_audit=True,
        expect="refused",
        explain=(
            "The audit checklist here is a stale version without the incentive "
            "question, so it passes the referral bonus that the Datalog rules block. "
            "When the two encodings disagree, regulog refuses to act."
        ),
        tags=["two engines"],
    ),
]


def list_scenarios() -> List[Scenario]:
    return list(SCENARIOS)


def get_scenario(scenario_id: str) -> Scenario:
    for s in SCENARIOS:
        if s.id == scenario_id:
            return s
    raise KeyError(
        f"unknown scenario {scenario_id!r}; available: {', '.join(s.id for s in SCENARIOS)}"
    )


__all__ = ["SCENARIOS", "Scenario", "get_scenario", "list_scenarios"]
