"""Jurisdiction profiles for regulatory-style classification.

Each jurisdiction can be classified as rule-based, principle-based, or
outcome-based. This determines which reasoning engine the verifier uses.
"""

from __future__ import annotations

from dataclasses import dataclass

from regulog_core.types import JurisdictionType


@dataclass
class JurisdictionProfile:
    """Profile describing a jurisdiction's regulatory style."""

    jurisdiction_id: str
    jurisdiction_type: JurisdictionType
    description: str = ""
    default_escalation_threshold: float = 0.6


__all__ = ["JurisdictionProfile"]
