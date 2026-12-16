"""
AggregatedRulesObject - Output from RuleAggregatorAgent

Represents merged rules from multiple documents with conflict detection.
Enables compositional verification by querying upstream RuleExtractionObjects.
"""

from typing import Dict, List, Any
from dataclasses import dataclass
from .verification_object import SquirrelVerificationObject
from .rule_extraction_object import RuleExtractionObject


@dataclass
class AggregatedRule:
    """Rule merged from multiple sources"""
    aggregated_rule_id: str
    source_rule_ids: List[str]  # Original rule IDs that were merged
    rule_text: str
    rule_type: str
    confidence: float
    source_documents: List[str]  # Documents where rules came from
    is_merged: bool
    merge_strategy: str = None  # consensus, hierarchical, etc.
    similarity_score: float = 0.0  # How similar the merged rules were (default for non-merged)
    conflict_detected: bool = False
    conflict_description: str = ""

    def __post_init__(self):
        # If not merged, calculate similarity as list (for single source)
        if not self.is_merged and self.similarity_score == 0.0:
            # For non-merged rules, similarity_score should be a list or single value
            # Set to list of single confidence value for compatibility
            pass

    def to_dict(self) -> Dict[str, Any]:
        return {
            'aggregated_rule_id': self.aggregated_rule_id,
            'source_rule_ids': self.source_rule_ids,
            'rule_text': self.rule_text,
            'rule_type': self.rule_type,
            'confidence': self.confidence,
            'source_documents': self.source_documents,
            'is_merged': self.is_merged,
            'merge_strategy': self.merge_strategy,
            'similarity_score': self.similarity_score,
            'conflict_detected': self.conflict_detected,
            'conflict_description': self.conflict_description
        }


@dataclass
class Conflict:
    """Detected conflict between rules"""
    conflict_id: str
    conflicting_rule_ids: List[str]
    conflict_type: str  # contradiction, ambiguity, precedence_unclear
    severity: str  # low, medium, high, critical
    description: str
    requires_manual_review: bool = False

    def to_dict(self) -> Dict[str, Any]:
        return {
            'conflict_id': self.conflict_id,
            'conflicting_rule_ids': self.conflicting_rule_ids,
            'conflict_type': self.conflict_type,
            'severity': self.severity,
            'description': self.description,
            'requires_manual_review': self.requires_manual_review
        }


class AggregatedRulesObject(SquirrelVerificationObject):
    """
    Verification object produced by RuleAggregatorAgent.

    Example composition from paper Section 3.3.5:
    ```python
    def aggregate_rules(pdf_results: List[RuleExtractionObject]):
        reliable_rules = []
        for result in pdf_results:
            state = result.get_verification_state()
            if state['verification_context']['is_valid']:
                high_conf = result.query(lambda r: r.confidence > 0.8)
                reliable_rules.extend(high_conf)
        return AggregatedRulesObject(reliable_rules, conflicts)
    ```
    """

    def __init__(self,
                 aggregated_rules: List[AggregatedRule],
                 conflicts: List[Conflict],
                 upstream_objects: List[RuleExtractionObject],
                 metadata: Dict[str, Any],
                 agent_name: str = "RuleAggregatorAgent"):
        """
        Initialize aggregated rules object.

        Args:
            aggregated_rules: List of merged rules
            conflicts: Detected conflicts between rules
            upstream_objects: Source RuleExtractionObjects (for composition)
            metadata: Additional metadata
            agent_name: Name of agent
        """
        data = {
            'aggregated_rules': [rule.to_dict() for rule in aggregated_rules],
            'conflicts': [conflict.to_dict() for conflict in conflicts],
            'aggregation_stats': {
                'total_aggregated': len(aggregated_rules),
                'total_conflicts': len(conflicts),
                'critical_conflicts': sum(1 for c in conflicts if c.severity == 'critical')
            }
        }

        metadata['upstream_summary'] = [
            obj.get_verification_state() for obj in upstream_objects
        ]

        super().__init__(data, metadata, agent_name)
        self.aggregated_rules = aggregated_rules
        self.conflicts = conflicts
        self.upstream_objects = upstream_objects

    def _perform_specific_validation(self) -> Dict[str, bool]:
        """Validate aggregation quality"""
        checks = {}

        # Check we have rules
        checks['has_aggregated_rules'] = len(self.aggregated_rules) > 0

        # Check all rules have source IDs
        checks['all_have_sources'] = all(
            rule.source_rule_ids for rule in self.aggregated_rules
        )

        # Check conflicts are properly documented
        checks['conflicts_documented'] = all(
            c.description and c.conflicting_rule_ids for c in self.conflicts
        )

        # Check no critical unresolved conflicts (for now, just flag them)
        critical_conflicts = [c for c in self.conflicts if c.severity == 'critical']
        checks['no_critical_conflicts'] = len(critical_conflicts) == 0

        # Verify upstream objects were valid
        checks['upstream_valid'] = all(
            obj.verification_context and obj.verification_context.is_valid
            for obj in self.upstream_objects
            if obj.verification_context
        )

        return checks

    def _get_data_summary(self) -> Dict[str, Any]:
        """Generate summary for verification state"""
        return {
            'total_aggregated_rules': len(self.aggregated_rules),
            'total_conflicts': len(self.conflicts),
            'conflict_severity': {
                'critical': sum(1 for c in self.conflicts if c.severity == 'critical'),
                'high': sum(1 for c in self.conflicts if c.severity == 'high'),
                'medium': sum(1 for c in self.conflicts if c.severity == 'medium'),
                'low': sum(1 for c in self.conflicts if c.severity == 'low')
            },
            'avg_similarity': sum(r.similarity_score for r in self.aggregated_rules) / len(self.aggregated_rules) if self.aggregated_rules else 0.0,
            'upstream_count': len(self.upstream_objects)
        }

    def query(self, predicate) -> List[AggregatedRule]:
        """Query aggregated rules by predicate"""
        return [rule for rule in self.aggregated_rules if predicate(rule)]

    def get_conflicts_by_severity(self, severity: str) -> List[Conflict]:
        """Get conflicts of specific severity"""
        return [c for c in self.conflicts if c.severity == severity]

    def get_rules_without_conflicts(self) -> List[AggregatedRule]:
        """Get rules that have no detected conflicts"""
        return self.query(lambda r: not r.conflict_detected)

    def get_upstream_provenance(self, rule_id: str) -> List[Dict[str, Any]]:
        """
        Query upstream objects for provenance of source rules.

        Args:
            rule_id: Can be either an aggregated_rule_id or a source_rule_id

        This demonstrates object-level composition: we programmatically
        query predecessor objects to build complete provenance chains.
        """
        provenance_chain = []

        # Try to find as aggregated rule ID first
        agg_rule = next((r for r in self.aggregated_rules if r.aggregated_rule_id == rule_id), None)

        # If not found, look for aggregated rules containing this as a source rule
        if not agg_rule:
            # Check if this is a source rule ID in any aggregated rule
            for r in self.aggregated_rules:
                if rule_id in r.source_rule_ids:
                    agg_rule = r
                    break

        if not agg_rule:
            return provenance_chain

        # Query each upstream object for source rules
        for source_rule_id in agg_rule.source_rule_ids:
            for upstream_obj in self.upstream_objects:
                prov = upstream_obj.get_provenance(source_rule_id)
                if prov:
                    provenance_chain.append(prov)

        return provenance_chain

    def _generate_squirrel_class(self) -> str:
        """Generate Squirrel class"""
        return """
class AggregatedRulesResult {
    constructor(rules, conflicts, metadata) {
        this.rules = rules;
        this.conflicts = conflicts;
        this.metadata = metadata;
    }

    function get_provenance(rule_id) {
        local rule = this.find_rule(rule_id);
        if (rule) {
            return {
                source_rules: rule.source_rule_ids,
                similarity: rule.similarity_score,
                merged_from: rule.source_rule_ids.len() + " sources"
            };
        }
        return null;
    }

    function find_rule(rule_id) {
        foreach (rule in this.rules) {
            if (rule.aggregated_rule_id == rule_id) {
                return rule;
            }
        }
        return null;
    }

    function validate() {
        return this.rules.len() > 0 &&
               this.get_conflicts_by_severity("critical").len() == 0;
    }

    function get_conflicts_by_severity(severity) {
        local result = [];
        foreach (conflict in this.conflicts) {
            if (conflict.severity == severity) {
                result.append(conflict);
            }
        }
        return result;
    }

    function query(predicate) {
        return this.rules.filter(predicate);
    }

    function get_verification_state() {
        return {
            rule_count: this.rules.len(),
            conflict_count: this.conflicts.len(),
            critical_conflicts: this.get_conflicts_by_severity("critical").len(),
            aggregation_valid: this.validate()
        };
    }
}
"""

    def _generate_squirrel_instance(self) -> str:
        """Generate instance creation code"""
        summary = self._get_data_summary()
        return f"""
// Create aggregated rules result
local aggregation_result = AggregatedRulesResult(
    {len(self.aggregated_rules)},
    {len(self.conflicts)},
    {{
        avg_similarity: {summary['avg_similarity']:.2f},
        upstream_sources: {summary['upstream_count']}
    }}
);

// Audit trail
print("=== Rule Aggregation Results ===");
print("Total aggregated rules: " + aggregation_result.rules.len());
print("Conflicts detected: " + aggregation_result.conflicts.len());
print("Critical conflicts: " + aggregation_result.get_conflicts_by_severity("critical").len());
print("Validation: " + (aggregation_result.validate() ? "PASS" : "FAIL"));
"""

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'AggregatedRulesObject':
        """Deserialize from dictionary"""
        rules = [
            AggregatedRule(
                aggregated_rule_id=r['aggregated_rule_id'],
                source_rule_ids=r['source_rule_ids'],
                rule_text=r['rule_text'],
                rule_type=r['rule_type'],
                confidence=r['confidence'],
                source_documents=r.get('source_documents', []),
                is_merged=r.get('is_merged', False),
                merge_strategy=r.get('merge_strategy'),
                similarity_score=r.get('similarity_score', 0.0),
                conflict_detected=r.get('conflict_detected', False),
                conflict_description=r.get('conflict_description', '')
            )
            for r in data['data']['aggregated_rules']
        ]

        conflicts = [
            Conflict(
                conflict_id=c['conflict_id'],
                conflicting_rule_ids=c.get('conflicting_rule_ids', c.get('rule_ids', [])),
                conflict_type=c['conflict_type'],
                severity=c['severity'],
                description=c['description'],
                requires_manual_review=c.get('requires_manual_review', False)
            )
            for c in data['data']['conflicts']
        ]

        # Note: upstream_objects can't be reconstructed from dict alone
        # In practice, they would be passed separately or reconstructed
        return cls(
            aggregated_rules=rules,
            conflicts=conflicts,
            upstream_objects=[],
            metadata=data.get('metadata', {}),
            agent_name=data.get('agent_name', 'RuleAggregatorAgent')
        )
