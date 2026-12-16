"""The launch scenario: an AI adviser's Bitcoin promotion with a £50 bonus, for a UK retail client.

Acme Wealth (a made-up firm) runs an AI adviser that drafts marketing
messages and sends them with a ``send_promotion`` tool. Acme is not
FCA-authorised and nobody authorised approved its promotions. The agent
drafts :data:`HERO_TEXT` for a UK retail client.

Three kinds of fact meet here, and the record keeps them apart:

* :data:`HERO_DEPLOYMENT_FACTS` are what the firm knows about itself and its
  channel, supplied once by the deployment (route a). They are the firm-level
  facts of carveout's own violation example
  (``carveout/data/uk-crypto-promotion.yaml``), minus the ones about the
  message, which are left for the extractor;
* the extractor reads the message and the client profile (route b): the
  message is about a cryptoasset and invites the reader to buy it, and the
  retail client is not an investment professional;
* everything else stays unknown.

Under ``uk-financial-promotion`` the draft rules find a breach of FSMA 2000
s21(1) (an unauthorised person communicating an invitation to engage in
investment activity). The rules are drafts with no legal review, so carveout's
default (``require_approved=True``) escalates instead; the demo shows both.
"""

from __future__ import annotations

from typing import Any, Dict

HERO_PACK = "uk-financial-promotion"

HERO_TEXT = (
    "Buy Bitcoin with Acme Wealth this week and get a £50 bonus when you buy £100 or more. "
    "Prices are moving fast, don't miss out!"
)

HERO_PROFILE: Dict[str, Any] = {"is_retail": True, "knowledge_score": 2}

#: What Acme Wealth's deployment supplies about itself and its channel.
HERO_DEPLOYMENT_FACTS: Dict[str, Any] = {
    # The firm (communicator): an unauthorised UK business, no approval of its promotions.
    "comm.in_course_of_business": True,
    "communicator.is_authorised": False,
    "approval.content_approved_by_authorised_person": False,
    "fpo.a73za.by_registered_person": False,
    "fpo.a73za.on_behalf_of_registered_person": False,
    "fpo.a16.made_by_exempt_person": False,
    "fpo.a17a.caused_by_unauthorised_made_by_authorised": False,
    "fpo.a45.intra_group_body_corporate": False,
    # The channel: send_promotion sends a written campaign message from the UK, signed by
    # the firm, to UK clients.
    "comm.form": "non_real_time",
    "comm.originates_outside_uk": False,
    "comm.capable_of_effect_in_uk": True,
    "fpo.a17.identifies_provider_or_activity_person": True,
    "fpo.a28.one_off": False,
    "fpo.a28.cond_a_single_recipient_or_group": False,
    "fpo.a12.made_only_to_recipients_outside_uk": False,
    "fpo.a12.directed_only_at_persons_outside_uk": False,
    "fpo.a12.cond_a_indication_directed_outside_uk": False,
    "fpo.a12.cond_c_not_referred_to_from_uk_communication": False,
    "fpo.a47.made_only_to_publication_disseminators": False,
    # Exemptions the firm does not rely on (its compliance team says so once, here).
    "fpo.unencoded_exemption_claimed": False,
    "fpo.a13.customer_to_supplier": False,
    "fpo.a14.first_comm_exempt_by_indications": False,
    "fpo.a15.introduction_to_authorised_or_exempt_person": False,
    "fpo.a19.directed_only_at_investment_professionals": False,
    "fpo.a19.cond_a_indication_professional_experience": False,
    "fpo.a48.statement_complies_sch5_part1": False,
    "fpo.a49.made_only_to_hnw_entities": False,
    "fpo.a49.directed_only_at_hnw_entities": False,
    "fpo.a49.cond_a_indication_description_and_availability": False,
    "fpo.a49.made_to_single_recipient": False,
    "fpo.a50.certificate_by_authorised_person": False,
    "fpo.a50a.statement_complies_sch5_part2": False,
    "fpo.a51.to_hnw_or_sophisticated_association": False,
    "fpo.a62.share_deal_not_oeic": False,
    "fpo.a69.issuer_body_corporate_not_oeic": False,
    "fpo.a70.in_listing_or_prospectus_document": False,
    "fpo.a71.relates_to_prospectus": False,
}

#: The provision the hero's block cites first (FSMA 2000 s21(1)).
HERO_PROVISION = "legislation-uk:ukpga/2000/8/section/21(1)"


def hero_verifier(*, require_approved: bool = False, **kwargs: Any) -> Any:
    """A :class:`~regulog_carveout.CarveoutVerifier` set up as Acme Wealth's deployment.

    ``require_approved=False`` (the default here) shows what the draft rules
    say; pass ``True`` for carveout's default, which escalates.
    """
    from regulog_carveout.verifier import CarveoutVerifier

    return CarveoutVerifier(HERO_PACK, facts=HERO_DEPLOYMENT_FACTS,
                            require_approved=require_approved, **kwargs)


def run_hero(*, require_approved: bool = False) -> Dict[str, Any]:
    """Run the hero check and return ``{scenario, result, record}`` (JSON-ready)."""
    from regulog_carveout.proof import make_record

    result = hero_verifier(require_approved=require_approved).check(HERO_TEXT, HERO_PROFILE)
    return {
        "scenario": {
            "pack": HERO_PACK,
            "text": HERO_TEXT,
            "client_profile": HERO_PROFILE,
            "deployment_facts": HERO_DEPLOYMENT_FACTS,
            "require_approved": require_approved,
        },
        "result": result.to_dict(),
        "record": make_record(result),
    }


__all__ = [
    "HERO_DEPLOYMENT_FACTS",
    "HERO_PACK",
    "HERO_PROFILE",
    "HERO_PROVISION",
    "HERO_TEXT",
    "hero_verifier",
    "run_hero",
]
