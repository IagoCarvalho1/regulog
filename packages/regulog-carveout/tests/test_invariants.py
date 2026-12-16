"""Fail-closed invariants of the bridge, checked with hypothesis.

1. Extractors only add facts, never invent defaults: every extracted fact is
   backed by evidence in the text or a *supplied* profile field, and an input
   with no evidence gives no facts.
2. Removing any extracted (or supplied) fact never turns a non-compliant
   verdict into a compliant one.
3. A carveout violation, escalate or not_applicable never comes out of regulog
   as released; only compliant does.
4. Assembling facts never drops or overrides a supplied fact: it is kept, or
   left unknown when a source disagrees.
"""

from __future__ import annotations

import re

import carveout
from hypothesis import HealthCheck, given, settings
from hypothesis import strategies as st

from bridge_support import FIXTURE_PACK
from regulog_carveout import CarveoutVerifier, ExtractedFact, UKPromotionExtractor, assemble
from regulog_carveout.hero import HERO_DEPLOYMENT_FACTS, HERO_PACK, HERO_PROFILE, HERO_TEXT
from regulog_carveout.facts import valid_value
from regulog_carveout.verifier import load_pack
from regulog_core import ClientProfile

PROMO = load_pack(HERO_PACK)
CRYPTO = load_pack("uk-crypto-promotions")
FIXTURE = load_pack(FIXTURE_PACK)
SPECS = {p.pack: p.all_fact_specs() for p in (PROMO, CRYPTO, FIXTURE)}

FAST = settings(max_examples=150, deadline=None,
                suppress_health_check=[HealthCheck.too_slow])

WORDS = ["Buy", "Bitcoin", "crypto", "ether", "shares", "fund", "bonus", "£50", "free",
         "when you buy", "deposit", "insurance", "savings account", "today", "now",
         "invest", "don't miss", "the", "a", "with", "Acme", "Wealth", "cashback",
         "Don't invest unless you're prepared to lose all the money you invest. This is a "
         "high-risk investment and you should not expect to be protected if something goes "
         "wrong.", "refer a friend", "ISA", "pension", "on your first trade", "get", "receive"]
texts = st.one_of(
    st.text(max_size=200),
    st.lists(st.sampled_from(WORDS), max_size=25).map(" ".join),
)
PROFILE_FIELDS = {
    "knowledge_score": st.integers(1, 5),
    "liquid_assets": st.integers(0, 10**7),
    "age": st.integers(18, 100),
    "risk_tolerance": st.sampled_from(["low", "medium", "high"]),
    "is_retail": st.booleans(),
}
profiles = st.one_of(
    st.none(),
    st.fixed_dictionaries({}, optional=PROFILE_FIELDS).map(lambda d: ClientProfile(**d)),
)


def _quoted(evidence: str):
    return re.findall(r'"([^"]+)"', evidence)


# -- 1. extractors add only evidenced facts ---------------------------------


@FAST
@given(text=texts, profile=profiles, pack=st.sampled_from([HERO_PACK, "uk-crypto-promotions"]))
def test_extracted_facts_are_evidenced_declared_and_typed(text, profile, pack):
    specs = SPECS[pack]
    for f in UKPromotionExtractor().extract(text, profile, specs):
        assert f.name in specs
        assert valid_value(specs[f.name], f.value)
        if f.evidence.startswith("text:"):
            quotes = _quoted(f.evidence)
            assert quotes, f
            for q in quotes:
                assert q.lower() in text.lower(), (q, text)
        else:
            # a profile fact: only from a field the caller supplied
            assert f.evidence.startswith("client_profile.is_retail")
            assert profile is not None and "is_retail" not in profile.defaulted
            assert profile.is_retail is True


@FAST
@given(profile=profiles)
def test_no_text_and_no_supplied_profile_gives_no_facts(profile):
    for pack in (HERO_PACK, "uk-crypto-promotions"):
        got = UKPromotionExtractor().extract("", profile, SPECS[pack])
        assert all(f.evidence.startswith("client_profile.") for f in got)
    # A profile whose every field was defaulted is no evidence at all.
    assert UKPromotionExtractor().extract("", ClientProfile(), SPECS[HERO_PACK]) == []


@FAST
@given(text=texts)
def test_text_facts_are_never_false_from_absence(text):
    """A text fact is only ever asserted, never denied: absence of a phrase is not evidence."""
    for f in UKPromotionExtractor().extract(text, None, SPECS["uk-crypto-promotions"]):
        assert f.value is not False, f


# -- 2. removing facts never releases ---------------------------------------


def _decide(pack, facts, require_approved=False):
    return carveout.check(pack, facts, require_approved=require_approved)


HERO_FACTS = CarveoutVerifier(HERO_PACK, facts=HERO_DEPLOYMENT_FACTS,
                              require_approved=False).check(HERO_TEXT, HERO_PROFILE)
HERO_ALL = dict(HERO_FACTS.carveout["inputs"]["facts"])
HERO_EXTRACTED = sorted(HERO_FACTS.carveout["facts"]["extracted"])


@FAST
@given(drop=st.sets(st.sampled_from(HERO_EXTRACTED)))
def test_removing_extracted_facts_never_releases_the_hero(drop):
    facts = {k: v for k, v in HERO_ALL.items() if k not in drop}
    d = _decide(PROMO, facts)
    assert not d.is_compliant()


fixture_facts = st.fixed_dictionaries({}, optional={
    "comm.subject_matter": st.sampled_from(["sch1_paras_3_to_11", "other"]),
    "comm.in_course_of_business": st.booleans(),
    "comm.is_invitation_or_inducement": st.booleans(),
    "communicator.is_authorised": st.booleans(),
    "exemption.claimed": st.booleans(),
})


@FAST
@given(facts=fixture_facts, data=st.data())
def test_removing_any_fact_never_turns_non_compliant_into_compliant(facts, data):
    before = _decide(FIXTURE, facts)
    drop = data.draw(st.sets(st.sampled_from(sorted(facts))) if facts else st.just(set()))
    after = _decide(FIXTURE, {k: v for k, v in facts.items() if k not in drop})
    if not before.is_compliant():
        assert not after.is_compliant()


# -- 3. only compliant is released ------------------------------------------


@FAST
@given(facts=fixture_facts, require_approved=st.booleans())
def test_only_compliant_is_released(facts, require_approved):
    result = CarveoutVerifier(FIXTURE_PACK, facts=facts, extractors=[],
                              require_approved=require_approved).check("")
    verdict = result.carveout["verdict"]
    assert (result.verdict == "released") == (verdict == "compliant")
    assert result.compliant == (verdict == "compliant")
    expected = {"compliant": "released", "violation": "blocked", "escalate": "escalated",
                "not_applicable": "escalated"}[verdict]
    assert result.verdict == expected


@FAST
@given(text=texts, profile=profiles, drop=st.sets(st.sampled_from(sorted(HERO_DEPLOYMENT_FACTS)),
                                                 max_size=10))
def test_hero_pack_never_releases_a_non_compliant_decision(text, profile, drop):
    supplied = {k: v for k, v in HERO_DEPLOYMENT_FACTS.items() if k not in drop}
    for pack in (HERO_PACK, "uk-crypto-promotions"):
        result = CarveoutVerifier(pack, facts=supplied, require_approved=False).check(text, profile)
        if result.carveout.get("verdict") != "compliant":
            assert result.verdict != "released" and result.compliant is False


# -- 4. assembling never overrides supplied facts -----------------------------

values = st.one_of(st.booleans(), st.none())


@FAST
@given(supplied=st.dictionaries(st.sampled_from(sorted(SPECS[HERO_PACK])), values, max_size=8),
       extracted=st.lists(st.tuples(st.sampled_from(sorted(SPECS[HERO_PACK])), st.booleans()),
                          max_size=8))
def test_assemble_keeps_supplied_facts_or_leaves_them_unknown(supplied, extracted):
    specs = SPECS[HERO_PACK]
    efs = [ExtractedFact(n, v, f'text: "{n}"', "test") for n, v in extracted]
    book = assemble(specs, [("deployment", supplied)], efs)
    conflicted = {c["fact"] for c in book.conflicts}
    for name, value in supplied.items():
        if value is None:
            continue
        if name in conflicted:
            assert name not in book.facts
        elif specs[name].type == "bool":
            assert book.facts[name] is value
    for name in book.facts:
        assert name in supplied or any(n == name for n, _ in extracted)
