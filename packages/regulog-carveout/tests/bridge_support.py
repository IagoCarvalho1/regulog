"""Constants shared by the bridge tests."""

from pathlib import Path

FIXTURES = Path(__file__).resolve().parent / "fixtures"
FIXTURE_PACK = FIXTURES / "packs" / "regulog-fixture-s21"

#: Facts that make the fixture pack's rule fire (a definite violation).
VIOLATING = {
    "comm.subject_matter": "sch1_paras_3_to_11",
    "comm.in_course_of_business": True,
    "comm.is_invitation_or_inducement": True,
    "communicator.is_authorised": False,
    "exemption.claimed": False,
}
