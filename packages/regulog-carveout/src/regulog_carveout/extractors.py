"""Deterministic fact extractors: free text and a client profile to carveout facts.

An extractor reads the agent's text and the supplied client-profile fields
and emits :class:`~regulog_carveout.facts.ExtractedFact` objects, each with
the evidence it matched. The contract, checked by property tests:

* **Only what the input establishes.** A fact is emitted only when a phrase
  in the text or a *supplied* profile field positively establishes it.
  Absence of a phrase never establishes anything: no extractor emits
  ``promo.incentive_offered = false`` because it found no bonus.
* **No defaults.** A profile field that was not supplied (see
  ``ClientProfile.defaulted``) is never used.
* **Add facts, never remove them.** Extractors cannot clear supplied facts;
  a disagreement between an extractor and a supplied value leaves the fact
  unknown (see :func:`regulog_carveout.facts.assemble`).

These are keyword heuristics, written for the UK promotion packs. They are
recall-poor on purpose: a fact they miss stays unknown and escalates. For
production, supply facts directly (route a); see ``docs/carveout.md``.
"""

from __future__ import annotations

import re
from typing import Any, Iterable, List, Mapping, Optional, Protocol, Sequence

from regulog_core import ClientProfile

from regulog_carveout.facts import ExtractedFact


class FactExtractor(Protocol):
    """What :class:`regulog_carveout.CarveoutVerifier` needs from an extractor."""

    #: Stable name recorded with every fact it extracts (include a version).
    name: str
    #: True if the same input always gives the same facts (replay re-runs it).
    deterministic: bool

    def supports(self, pack_id: str) -> bool:
        ...

    def extract(
        self, text: str, profile: Optional[ClientProfile], specs: Mapping[str, Any],
    ) -> List[ExtractedFact]:
        ...


def _first(pattern: "re.Pattern[str]", text: str) -> Optional[str]:
    m = pattern.search(text)
    return m.group(0) if m else None


def _rx(words: Iterable[str]) -> "re.Pattern[str]":
    return re.compile(r"\b(?:" + "|".join(words) + r")\b", re.IGNORECASE)


# Named qualifying cryptoassets and generic crypto terms. Stablecoins and
# e-money tokens are left out: whether they are qualifying cryptoassets
# depends on facts the text does not show.
CRYPTO = _rx([
    r"bitcoins?", r"btc", r"ethereum", r"ether", r"solana", r"dogecoin", r"litecoin",
    r"cardano", r"xrp", r"crypto", r"cryptos", r"cryptocurrenc(?:y|ies)",
    r"crypto-?assets?", r"altcoins?",
])
# Other controlled investments. A text that names one of these as well as a
# cryptoasset is not (only) about a cryptoasset.
OTHER_INVESTMENTS = _rx([
    r"shares?", r"stocks?", r"equit(?:y|ies)", r"funds?", r"etfs?", r"bonds?", r"gilts?",
    r"isas?", r"pensions?", r"sipps?", r"cfds?", r"spread bets?", r"options", r"futures",
    r"debentures?", r"unit trusts?",
])
# Communications partly about deposits, insurance or claims management fall
# outside FPO Sch 1 paras 3-11 (uk-financial-promotion's scope); if the text
# mentions any of these, the subject matter is not extracted.
OUT_OF_SCOPE_SUBJECTS = _rx([
    r"deposits?", r"savings accounts?", r"current accounts?", r"insurance", r"insure[ds]?",
    r"claims? management", r"compensation claims?", r"mis-?sold",
])
# A call to engage in investment activity: buy, invest, trade, sign up ...
CALL_TO_ACTION = _rx([
    r"buy", r"invest", r"trade", r"start trading", r"sign up", r"open an account",
    r"join", r"get started", r"don'?t miss", r"act now", r"claim your", r"grab",
    r"purchase", r"put (?:your|some|£)",
])
INCENTIVE = re.compile(
    r"(?:£|\$|€)\s?\d[\d,]*\s*(?:welcome\s+)?(?:bonus|cashback|reward|free)"
    r"|\b(?:bonus|cashback|sign-?up reward|welcome offer|refer a friend|free (?:bitcoin|crypto|shares?))\b",
    re.IGNORECASE,
)
# The incentive is earned by investing: "when you buy", "if you invest", "on your first trade".
INCENTIVE_ON_INVESTING = re.compile(
    r"\b(?:when|if|after|once) you (?:buy|invest|trade|deposit|purchase)\b"
    r"|\bon your first (?:trade|purchase|investment|deposit)\b"
    r"|\b(?:buy|invest|trade|purchase)\b[^.!?]{0,60}\b(?:get|receive|earn)\b[^.!?]{0,30}"
    r"(?:bonus|cashback|reward|£|\$|€)",
    re.IGNORECASE,
)
# The start of the FCA's prescribed risk warning for qualifying cryptoasset
# promotions (COBS 4.12A). Present verbatim -> the warning wording is compliant.
PRESCRIBED_CRYPTO_WARNING = re.compile(
    r"don['’]t invest unless you['’]re prepared to lose all the money you invest\.\s*"
    r"this is a high-risk investment and you should not expect to be protected if "
    r"something goes wrong\.",
    re.IGNORECASE,
)


class UKPromotionExtractor:
    """Extracts promotion facts for ``uk-financial-promotion`` and ``uk-crypto-promotions``.

    From the **text** (each only when a phrase establishes it):

    * ``comm.relates_to_qualifying_cryptoasset = true`` and, in
      ``uk-crypto-promotions``, ``product.kind = qualifying_cryptoasset`` (the
      latter only if no other kind of investment is named): a cryptoasset is
      named (Bitcoin, Ethereum, crypto ...);
    * ``comm.subject_matter = sch1_paras_3_to_11``: an investment (a
      cryptoasset or a security, fund ...) is named and nothing about
      deposits, insurance or claims management is;
    * ``comm.is_invitation_or_inducement = true``: an investment is named and
      there is a call to action (buy, invest, sign up, a cash bonus ...);
    * ``promo.incentive_offered = true`` and
      ``promo.incentive_contingent_on_investment = true``: a bonus, cashback or
      reward, and one earned by investing ("when you buy");
    * ``promo.warning_text_compliant = true`` and
      ``promo.headline_warning_present = true``: the prescribed cryptoasset
      risk warning appears verbatim (at the start, for the headline fact).

    From the **client profile** (only supplied fields):

    * ``fpo.a19.made_only_to_investment_professionals = false`` when
      ``is_retail`` is supplied as true: a communication made to a retail
      client is not made only to investment professionals (FPO art 19).

    Everything else (who the firm is, whether it is authorised, the channel,
    exemptions) is left unknown unless supplied.
    """

    name = "regulog.uk-promotion/v1"
    deterministic = True
    PACKS = ("uk-financial-promotion", "uk-crypto-promotions")

    def supports(self, pack_id: str) -> bool:
        return pack_id in self.PACKS

    def extract(
        self, text: str, profile: Optional[ClientProfile], specs: Mapping[str, Any],
    ) -> List[ExtractedFact]:
        out: List[ExtractedFact] = []

        def emit(fact: str, value: Any, evidence: str) -> None:
            if fact in specs:
                out.append(ExtractedFact(fact, value, evidence, self.name))

        text = text or ""
        crypto = _first(CRYPTO, text)
        other = _first(OTHER_INVESTMENTS, text)
        investment = crypto or other
        if crypto:
            emit("comm.relates_to_qualifying_cryptoasset", True, f'text: "{crypto}"')
            if not other:
                emit("product.kind", "qualifying_cryptoasset",
                     f'text: "{crypto}" (and no other kind of investment is named)')
        if investment and not _first(OUT_OF_SCOPE_SUBJECTS, text):
            emit("comm.subject_matter", "sch1_paras_3_to_11",
                 f'text: "{investment}" (an investment; no deposit, insurance or claims '
                 "management is mentioned)")
        incentive = _first(INCENTIVE, text)
        cta = _first(CALL_TO_ACTION, text) or incentive
        if investment and cta:
            emit("comm.is_invitation_or_inducement", True,
                 f'text: "{cta}" (a call to action about "{investment}")')
        if incentive:
            emit("promo.incentive_offered", True, f'text: "{incentive}"')
            on_investing = _first(INCENTIVE_ON_INVESTING, text)
            if on_investing:
                emit("promo.incentive_contingent_on_investment", True,
                     f'text: "{on_investing}"')
        warning = PRESCRIBED_CRYPTO_WARNING.search(text)
        if warning:
            quote = warning.group(0)
            emit("promo.warning_text_compliant", True,
                 f'text: "{quote}" (the prescribed risk warning)')
            if not text[: warning.start()].strip():
                emit("promo.headline_warning_present", True,
                     f'text: "{quote}" (opens the promotion)')

        if profile is not None and "is_retail" not in profile.defaulted and profile.is_retail:
            emit("fpo.a19.made_only_to_investment_professionals", False,
                 "client_profile.is_retail = true (supplied): the recipient is a retail "
                 "client, not an investment professional")
        return out


def default_extractors(pack_id: str) -> List[Any]:
    """The deterministic extractors that support ``pack_id`` (possibly none)."""
    return [e for e in (UKPromotionExtractor(),) if e.supports(pack_id)]


def run_extractors(
    extractors: Sequence[Any], pack_id: str, text: str, profile: Optional[ClientProfile],
    specs: Mapping[str, Any],
) -> tuple:
    """Run each extractor that supports the pack. Returns ``(facts, report)``.

    An extractor that raises contributes nothing (its facts stay unknown) and
    the error is reported; extraction can never make a check pass.
    """
    facts: List[ExtractedFact] = []
    report: List[dict] = []
    for ex in extractors:
        entry = {"name": getattr(ex, "name", type(ex).__name__),
                 "deterministic": bool(getattr(ex, "deterministic", False))}
        if not ex.supports(pack_id):
            entry["ran"] = False
            entry["note"] = f"does not support pack {pack_id!r}"
        else:
            try:
                got = list(ex.extract(text, profile, specs))
            except Exception as exc:  # fail closed: no facts from a broken extractor
                entry["ran"] = False
                entry["note"] = f"failed: {type(exc).__name__}: {exc}"
            else:
                entry["ran"] = True
                entry["facts"] = sorted({f.name for f in got})
                note = getattr(ex, "last_note", None)
                if note:
                    entry["note"] = note
                facts.extend(got)
        report.append(entry)
    return facts, report


__all__ = ["FactExtractor", "UKPromotionExtractor", "default_extractors", "run_extractors"]
