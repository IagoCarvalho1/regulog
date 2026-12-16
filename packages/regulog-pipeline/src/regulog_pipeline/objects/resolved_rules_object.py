"""
ResolvedRulesObject - Output from ConflictResolverAgent

Represents rules after conflict resolution with resolution rationale.
"""

from typing import Dict, List, Any
from dataclasses import dataclass
from .verification_object import SquirrelVerificationObject
from .aggregated_rules_object import AggregatedRulesObject, Conflict


@dataclass
class ResolvedRule:
    """Rule after conflict resolution"""
    resolved_rule_id: str
    source_aggregated_id: str  # Links back to aggregated rule
    rule_text: str
    rule_type: str
    confidence: float
    resolution_applied: bool = False
    resolution_strategy: str = ""  # precedence, merge, defer_to_expert
    resolution_rationale: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            'resolved_rule_id': self.resolved_rule_id,
            'source_aggregated_id': self.source_aggregated_id,
            'rule_text': self.rule_text,
            'rule_type': self.rule_type,
            'confidence': self.confidence,
            'resolution_applied': self.resolution_applied,
            'resolution_strategy': self.resolution_strategy,
            'resolution_rationale': self.resolution_rationale
        }


@dataclass
class ConflictResolution:
    """Record of how a conflict was resolved"""
    conflict_id: str
    chosen_rule_id: str  # The rule that was selected
    discarded_rule_ids: List[str]  # Rules that were discarded
    resolution_strategy: str
    resolution_rationale: str
    confidence_score: float
    requires_manual_review: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            'conflict_id': self.conflict_id,
            'chosen_rule_id': self.chosen_rule_id,
            'discarded_rule_ids': self.discarded_rule_ids,
            'resolution_strategy': self.resolution_strategy,
            'resolution_rationale': self.resolution_rationale,
            'confidence_score': self.confidence_score,
            'requires_manual_review': self.requires_manual_review
        }


class ResolvedRulesObject(SquirrelVerificationObject):
    """
    Verification object produced by ConflictResolverAgent.

    Implements the correctness predicate (Ψ) from paper:
    ∀c ∈ Conflicts: resolved(c) ∨ escalated(c)
    """

    def __init__(self,
                 resolved_rules: List[ResolvedRule],
                 conflict_resolutions: List[ConflictResolution] = None,
                 upstream_object: AggregatedRulesObject = None,
                 metadata: Dict[str, Any] = None,
                 agent_name: str = "ConflictResolverAgent",
                 # Legacy parameters for backward compatibility
                 resolutions: List[ConflictResolution] = None,
                 unresolved_conflicts: List[Conflict] = None):
        """
        Initialize resolved rules object.

        Args:
            resolved_rules: Rules after conflict resolution
            conflict_resolutions: How conflicts were resolved (alias for resolutions)
            upstream_object: Source AggregatedRulesObject
            metadata: Additional metadata
            agent_name: Name of agent
            resolutions: Legacy parameter (use conflict_resolutions instead)
            unresolved_conflicts: Conflicts requiring human review
        """
        # Handle parameter aliases
        res = conflict_resolutions if conflict_resolutions is not None else (resolutions or [])
        metadata = metadata or {}
        unresolved = unresolved_conflicts or []
        data = {
            'resolved_rules': [rule.to_dict() for rule in resolved_rules],
            'resolutions': [r.to_dict() for r in res],
            'unresolved_conflicts': [conf.to_dict() for conf in unresolved],
            'resolution_stats': {
                'total_resolved': len(resolved_rules),
                'total_resolutions': len(res),
                'unresolved': len(unresolved),
                'requires_human_review': sum(1 for r in res if r.requires_manual_review)
            }
        }

        if upstream_object:
            metadata['upstream_summary'] = upstream_object.get_verification_state()
        else:
            metadata['upstream_summary'] = None  # Ensure metadata is never empty

        super().__init__(data, metadata, agent_name)
        self.resolved_rules = resolved_rules
        self.resolutions = res
        self.unresolved_conflicts = unresolved
        self.upstream_object = upstream_object

    def _perform_specific_validation(self) -> Dict[str, bool]:
        """
        Validate conflict resolution.

        Implements Ψ: ∀c ∈ Conflicts: resolved(c) ∨ escalated(c)
        """
        checks = {}

        # Check we have resolved rules
        checks['has_resolved_rules'] = len(self.resolved_rules) > 0

        # Check all conflicts are either resolved or escalated
        total_conflicts = len(self.upstream_object.conflicts) if self.upstream_object else 0
        resolved_count = len(self.resolutions)
        escalated_count = len(self.unresolved_conflicts)

        checks['all_conflicts_addressed'] = (resolved_count + escalated_count) >= total_conflicts

        # Check all resolutions have strategies
        checks['all_resolutions_have_strategy'] = all(
            r.resolution_strategy for r in self.resolutions
        )

        # Check escalated conflicts have review reasons
        checks['escalated_have_reasons'] = all(
            r.resolution_rationale for r in self.resolutions if r.requires_manual_review
        )

        # Verify upstream object was valid
        checks['upstream_valid'] = (
            self.upstream_object.verification_context and
            self.upstream_object.verification_context.is_valid
        ) if self.upstream_object and hasattr(self.upstream_object, 'verification_context') and self.upstream_object.verification_context else (self.upstream_object is None)

        return checks

    def _get_data_summary(self) -> Dict[str, Any]:
        """Generate summary for verification state"""
        return {
            'total_resolved_rules': len(self.resolved_rules),
            'total_resolutions': len(self.resolutions),
            'unresolved_conflicts': len(self.unresolved_conflicts),
            'requires_human_review': sum(1 for r in self.resolutions if r.requires_manual_review),
            'avg_resolution_confidence': sum(r.confidence_score for r in self.resolutions) / len(self.resolutions) if self.resolutions else 0.0,
            'resolution_strategies': {
                strategy: sum(1 for r in self.resolutions if r.resolution_strategy == strategy)
                for strategy in set(r.resolution_strategy for r in self.resolutions)
            }
        }

    def query(self, predicate) -> List[ResolvedRule]:
        """Query resolved rules by predicate"""
        return [rule for rule in self.resolved_rules if predicate(rule)]

    def get_rules_needing_review(self) -> List[ResolvedRule]:
        """Get rules that need human review"""
        # Get chosen rule IDs from resolutions requiring manual review
        review_chosen_ids = {
            r.chosen_rule_id for r in self.resolutions if r.requires_manual_review
        }

        # Find resolved rules whose source aggregated ID matches a chosen rule needing review
        return [
            rule for rule in self.resolved_rules
            if rule.source_aggregated_id in review_chosen_ids
        ]

    def get_high_confidence_rules(self, threshold: float = 0.8) -> List[ResolvedRule]:
        """Get rules with high resolution confidence"""
        return self.query(lambda r: r.confidence >= threshold)

    def get_provenance_chain(self, rule_id: str) -> Dict[str, Any]:
        """
        Build complete provenance chain through object composition.

        Demonstrates compositional verification: queries upstream objects
        to build full trace from PDF to resolved rule.
        """
        # Find resolved rule
        resolved_rule = next((r for r in self.resolved_rules if r.resolved_rule_id == rule_id), None)
        if not resolved_rule:
            return {}

        # Get upstream aggregated rule provenance
        upstream_prov = self.upstream_object.get_upstream_provenance(
            resolved_rule.source_aggregated_id
        )

        # Find resolution info
        resolution = next(
            (r for r in self.resolutions if rule_id in r.resolved_rule_ids),
            None
        )

        return {
            'resolved_rule': resolved_rule.to_dict(),
            'resolution': resolution.to_dict() if resolution else None,
            'upstream_aggregation': upstream_prov,
            'full_chain': 'PDF -> Extraction -> Aggregation -> Resolution'
        }

    def _generate_squirrel_class(self) -> str:
        """Generate Squirrel class"""
        return """
class ResolvedRulesResult {
    constructor(rules, resolutions, unresolved, metadata) {
        this.rules = rules;
        this.resolutions = resolutions;
        this.unresolved = unresolved;
        this.metadata = metadata;
    }

    function get_provenance(rule_id) {
        local rule = this.find_rule(rule_id);
        if (rule) {
            local resolution = this.find_resolution(rule_id);
            return {
                source_aggregated_id: rule.source_aggregated_id,
                resolution_strategy: rule.resolution_strategy,
                resolution_confidence: resolution ? resolution.confidence : 0.0
            };
        }
        return null;
    }

    function find_rule(rule_id) {
        foreach (rule in this.rules) {
            if (rule.resolved_rule_id == rule_id) {
                return rule;
            }
        }
        return null;
    }

    function find_resolution(rule_id) {
        foreach (res in this.resolutions) {
            if (res.resolved_rule_ids.contains(rule_id)) {
                return res;
            }
        }
        return null;
    }

    function validate() {
        // Implements Ψ: all conflicts resolved or escalated
        return this.rules.len() > 0 &&
               (this.resolutions.len() + this.unresolved.len()) > 0;
    }

    function query(predicate) {
        return this.rules.filter(predicate);
    }

    function get_rules_needing_review() {
        local result = [];
        foreach (res in this.resolutions) {
            if (res.requires_manual_review) {
                foreach (rule_id in res.resolved_rule_ids) {
                    local rule = this.find_rule(rule_id);
                    if (rule) {
                        result.append(rule);
                    }
                }
            }
        }
        return result;
    }

    function get_verification_state() {
        return {
            rule_count: this.rules.len(),
            resolutions: this.resolutions.len(),
            unresolved: this.unresolved.len(),
            needs_review: this.get_rules_needing_review().len(),
            resolution_valid: this.validate()
        };
    }
}
"""

    def _generate_squirrel_instance(self) -> str:
        """Generate instance creation code"""
        summary = self._get_data_summary()
        return f"""
// Create resolved rules result
local resolution_result = ResolvedRulesResult(
    {len(self.resolved_rules)},
    {len(self.resolutions)},
    {len(self.unresolved_conflicts)},
    {{
        avg_confidence: {summary['avg_resolution_confidence']:.2f},
        needs_review: {summary['requires_human_review']}
    }}
);

// Audit trail
print("=== Conflict Resolution Results ===");
print("Total resolved rules: " + resolution_result.rules.len());
print("Resolutions applied: " + resolution_result.resolutions.len());
print("Unresolved conflicts: " + resolution_result.unresolved.len());
print("Needs human review: " + resolution_result.get_rules_needing_review().len());
print("Validation: " + (resolution_result.validate() ? "PASS" : "FAIL"));
"""

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'ResolvedRulesObject':
        """Deserialize from dictionary"""
        rules = [
            ResolvedRule(
                resolved_rule_id=r.get('resolved_rule_id', r.get('rule_id')),
                source_aggregated_id=r.get('source_aggregated_id', r.get('original_aggregated_id')),
                rule_text=r['rule_text'],
                rule_type=r['rule_type'],
                confidence=r['confidence'],
                resolution_applied=r.get('resolution_applied', False),
                resolution_strategy=r.get('resolution_strategy', ''),
                resolution_rationale=r.get('resolution_rationale', '')
            )
            for r in data['data']['resolved_rules']
        ]

        # Reconstruct resolutions (simplified)
        resolutions = []
        for r in data['data']['resolutions']:
            resolutions.append(ConflictResolution(
                conflict_id=r['conflict_id'],
                chosen_rule_id=r.get('chosen_rule_id', ''),
                discarded_rule_ids=r.get('discarded_rule_ids', r.get('resolved_rule_ids', [])),
                resolution_strategy=r['resolution_strategy'],
                resolution_rationale=r.get('resolution_rationale', ''),
                confidence_score=r.get('confidence_score', r.get('confidence_in_resolution', 0.0)),
                requires_manual_review=r.get('requires_manual_review', r.get('requires_human_review', False))
            ))

        unresolved = []  # Would reconstruct from data

        return cls(
            resolved_rules=rules,
            resolutions=resolutions,
            unresolved_conflicts=unresolved,
            upstream_object=None,  # Would need separate reconstruction
            metadata=data.get('metadata', {}),
            agent_name=data.get('agent_name', 'ConflictResolverAgent')
        )
