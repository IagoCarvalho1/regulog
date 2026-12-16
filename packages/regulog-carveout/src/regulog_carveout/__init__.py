"""carveout rule packs as a regulog backend.

**carveout is the rulebook; regulog is the guard that consults it from inside an agent.**

:class:`CarveoutVerifier` is a drop-in for ``regulog_core.ComplianceVerifier``:
pass it as ``verifier=`` to any regulog adapter, or select a pack with
``--rules-pack carveout:<pack-id>`` (CLI) or ``"rules_pack": "carveout:<pack-id>"``
(server). The agent gets carveout's fail-closed verdict, the verbatim text of
the provisions it cites, and a reproducible ``decision_id``::

    from regulog_carveout import CarveoutVerifier
    from regulog_integrations.base import ComplianceGate

    gate = ComplianceGate(verifier=CarveoutVerifier("uk-financial-promotion", facts=firm_facts),
                          client_profile={"is_retail": True})

Facts come from three routes, all recorded: supplied structured facts (the
recommended route for production), deterministic extractors
(:mod:`regulog_carveout.extractors`) and an optional LLM extractor
(:mod:`regulog_carveout.llm`). A fact nobody established stays unknown, and
unknown escalates.

carveout packs are drafts with no legal review (see :data:`CAVEAT`).
"""

from __future__ import annotations

from regulog_carveout._compat import (
    INSTALL_HINT,
    CarveoutUnavailable,
    carveout_available,
    require_carveout,
)
from regulog_carveout.extractors import UKPromotionExtractor, default_extractors
from regulog_carveout.facts import (
    ExtractedFact,
    FactBook,
    assemble,
    parse_scenario,
    scenario_with_facts,
)
from regulog_carveout.mapping import (
    CAVEAT,
    NOT_APPLICABLE_REASON,
    CarveoutComplianceResult,
    map_decision,
)
from regulog_carveout.proof import RECORD_KIND, is_carveout_record, make_record, replay
from regulog_carveout.verifier import DEFAULT, CarveoutVerifier, load_pack

__version__ = "0.3.0"

ONE_LINER = "carveout is the rulebook; regulog is the guard that consults it from inside an agent."

__all__ = [
    "CAVEAT",
    "DEFAULT",
    "INSTALL_HINT",
    "NOT_APPLICABLE_REASON",
    "ONE_LINER",
    "RECORD_KIND",
    "CarveoutComplianceResult",
    "CarveoutUnavailable",
    "CarveoutVerifier",
    "ExtractedFact",
    "FactBook",
    "UKPromotionExtractor",
    "__version__",
    "assemble",
    "carveout_available",
    "default_extractors",
    "is_carveout_record",
    "load_pack",
    "make_record",
    "map_decision",
    "parse_scenario",
    "replay",
    "require_carveout",
    "scenario_with_facts",
]
