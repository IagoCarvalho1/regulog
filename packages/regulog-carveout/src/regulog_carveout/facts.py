"""Facts for a carveout check, with where each one came from.

regulog's input is an agent's free text plus a client profile; carveout needs
typed facts. Facts reach a check by two routes, and both are recorded:

* **supplied**: structured facts handed over directly, by the deployment
  (``CarveoutVerifier(facts=...)``), by the call (``verify(..., facts=...)``)
  or by the agent inside the scenario (:func:`scenario_with_facts`);
* **extracted**: facts an extractor read from the text or the client profile,
  each with the extractor's name and the evidence it matched.

Everything a pack declares that neither route establishes stays **unknown**:
there are no defaults. Two sources that disagree about a fact make it unknown
too (a *conflict*), so disagreement can only escalate, never release.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any, Dict, List, Mapping, Optional, Sequence, Tuple

#: Key of the facts envelope an agent can put in a scenario string.
ENVELOPE_KEY = "carveout_facts"


@dataclass(frozen=True)
class ExtractedFact:
    """A fact an extractor established, and why.

    ``evidence`` is what the extractor matched: a span of the text
    (``text: "Bitcoin"``) or a supplied profile field (``client_profile.is_retail
    = true``). An extractor that cannot point to evidence must not emit a fact.
    """

    name: str
    value: Any
    evidence: str
    extractor: str

    def to_dict(self) -> Dict[str, Any]:
        return {"value": self.value, "extractor": self.extractor, "evidence": self.evidence}


def flatten(raw: Mapping[str, Any], prefix: str = "") -> Dict[str, Any]:
    """``{"comm": {"form": "x"}}`` -> ``{"comm.form": "x"}`` (carveout accepts both)."""
    out: Dict[str, Any] = {}
    for k, v in raw.items():
        key = f"{prefix}{k}"
        if isinstance(v, Mapping):
            out.update(flatten(v, key + "."))
        else:
            out[key] = v
    return out


def valid_value(spec: Any, value: Any) -> bool:
    """Whether ``value`` has the type a carveout ``FactSpec`` declares."""
    if spec.type == "bool":
        return isinstance(value, bool)
    if spec.type == "int":
        return isinstance(value, int) and not isinstance(value, bool)
    if spec.type == "enum":
        return isinstance(value, str) and value in (spec.values or [])
    return False


def scenario_with_facts(text: str, facts: Mapping[str, Any]) -> str:
    """Put structured carveout facts in a scenario string.

    Framework adapters pass only a scenario string and a client profile to the
    verifier, so an agent or a tool that knows facts (``comm.form``, say) can
    send them in the scenario::

        gate.check(scenario_with_facts("Get a £50 bonus on Bitcoin", {"comm.form": "non_real_time"}))

    :class:`regulog_carveout.CarveoutVerifier` reads them back with
    :func:`parse_scenario` and records them as supplied by ``call:scenario``.
    """
    return json.dumps({"text": text, ENVELOPE_KEY: dict(facts)}, ensure_ascii=False)


def parse_scenario(scenario: str) -> Tuple[str, Optional[Dict[str, Any]]]:
    """Split a scenario into ``(text, facts or None)``; see :func:`scenario_with_facts`.

    Only a JSON object with an ``"carveout_facts"`` mapping counts as an
    envelope; anything else is plain text.
    """
    s = scenario.strip() if isinstance(scenario, str) else ""
    if s.startswith("{") and ENVELOPE_KEY in s:
        try:
            data = json.loads(s)
        except ValueError:
            return scenario, None
        if isinstance(data, dict) and isinstance(data.get(ENVELOPE_KEY), Mapping):
            return str(data.get("text") or ""), dict(data[ENVELOPE_KEY])
    return scenario, None


@dataclass
class FactBook:
    """The facts of one check and their provenance.

    ``facts`` is what carveout receives. ``supplied``, ``extracted``,
    ``conflicts`` and ``unknown`` say where each fact came from, or why it is
    missing. ``rejected`` lists extracted values a pack does not accept
    (dropped, so they stay unknown).
    """

    facts: Dict[str, Any] = field(default_factory=dict)
    supplied: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    extracted: Dict[str, Dict[str, Any]] = field(default_factory=dict)
    conflicts: List[Dict[str, Any]] = field(default_factory=list)
    rejected: List[Dict[str, Any]] = field(default_factory=list)
    unknown: List[str] = field(default_factory=list)
    extractors: List[Dict[str, Any]] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "supplied": self.supplied,
            "extracted": self.extracted,
            "conflicts": self.conflicts,
            "rejected": self.rejected,
            "unknown": self.unknown,
            "extractors": self.extractors,
            "counts": {
                "supplied": len(self.supplied),
                "extracted": len(self.extracted),
                "conflicts": len(self.conflicts),
                "unknown": len(self.unknown),
                "declared": len(self.facts) + len(self.unknown),
            },
        }


def assemble(
    specs: Mapping[str, Any],
    supplied: Sequence[Tuple[str, Optional[Mapping[str, Any]]]],
    extracted: Sequence[ExtractedFact],
    extractors: Sequence[Dict[str, Any]] = (),
) -> FactBook:
    """Combine supplied and extracted facts for a pack with fact specs ``specs``.

    ``supplied`` is a list of ``(source, facts)``; ``None`` values mean unknown
    and are skipped. Supplied names a pack does not declare are passed through
    so carveout rejects them (``InputError``: the check then escalates).
    Extracted facts are only accepted for declared names with a valid value.
    A fact with two different values, from any two sources, is a conflict and
    is left unknown.
    """
    seen: Dict[str, List[Tuple[Any, str]]] = {}
    for source, facts in supplied:
        for name, value in flatten(facts or {}).items():
            if value is None:
                continue
            seen.setdefault(name, []).append((value, f"supplied:{source}"))

    book = FactBook(extractors=list(extractors))
    for ef in extracted:
        spec = specs.get(ef.name)
        if spec is None or not valid_value(spec, ef.value):
            book.rejected.append({"fact": ef.name, "value": ef.value, "extractor": ef.extractor,
                                  "reason": "not declared by the pack" if spec is None
                                  else f"not a valid {spec.type} value"})
            continue
        seen.setdefault(ef.name, []).append((ef.value, f"extracted:{ef.extractor}"))

    by_extractor = {(ef.name, ef.extractor): ef for ef in extracted}
    for name in sorted(seen):
        values = seen[name]
        distinct = []
        for v, _ in values:
            if not any(type(v) is type(d) and v == d for d in distinct):
                distinct.append(v)
        if len(distinct) > 1:
            book.conflicts.append({
                "fact": name,
                "values": [{"value": v, "from": src} for v, src in values],
                "resolution": "left unknown: the sources disagree",
            })
            continue
        value = distinct[0]
        book.facts[name] = value
        sources = [src for _, src in values]
        supplied_from = [s[len("supplied:"):] for s in sources if s.startswith("supplied:")]
        extracted_by = [s[len("extracted:"):] for s in sources if s.startswith("extracted:")]
        if supplied_from:
            entry: Dict[str, Any] = {"value": value, "source": ", ".join(supplied_from)}
            if extracted_by:
                entry["confirmed_by"] = extracted_by
            book.supplied[name] = entry
        else:
            ef = by_extractor[(name, extracted_by[0])]
            entry = ef.to_dict()
            if len(extracted_by) > 1:
                entry["also_extracted_by"] = extracted_by[1:]
            book.extracted[name] = entry

    book.unknown = sorted(n for n in specs if n not in book.facts)
    return book


__all__ = [
    "ENVELOPE_KEY",
    "ExtractedFact",
    "FactBook",
    "assemble",
    "flatten",
    "parse_scenario",
    "scenario_with_facts",
    "valid_value",
]
