"""
Squirrel Object-Level Integration

This module implements the Squirrel verification object system described in the regulog paper.
Agents produce queryable Squirrel objects with methods, enabling compositional verification
where downstream agents build upon verified predecessor state.
"""

from .verification_object import SquirrelVerificationObject, VerificationContext
from .rule_extraction_object import RuleExtractionObject, ExtractedRule
from .aggregated_rules_object import AggregatedRulesObject, AggregatedRule, Conflict
from .resolved_rules_object import ResolvedRulesObject, ResolvedRule, ConflictResolution
from .datalog_rules_object import DatalogRulesObject, DatalogRule, PredicateSignature

# Create alias for backward compatibility with tests
RuleConflict = Conflict

__all__ = [
    'SquirrelVerificationObject',
    'VerificationContext',
    'RuleExtractionObject',
    'ExtractedRule',
    'AggregatedRulesObject',
    'AggregatedRule',
    'Conflict',
    'RuleConflict',  # Alias
    'ResolvedRulesObject',
    'ResolvedRule',
    'ConflictResolution',
    'DatalogRulesObject',
    'DatalogRule',
    'PredicateSignature',
]
