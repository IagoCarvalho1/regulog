"""
DatalogRulesObject - Output from LogicSynthesizerAgent

Represents generated Datalog rules with predicate signatures for semantic matching.
Critical for building the predicate signature index described in the paper.
"""

from typing import Dict, List, Any, Set
from dataclasses import dataclass
from .verification_object import SquirrelVerificationObject
from .resolved_rules_object import ResolvedRulesObject


@dataclass
class DatalogRule:
    """Single Datalog rule with metadata"""
    rule_id: str
    datalog_text: str
    rule_type: str  # fact, rule, query
    predicates_used: List[str]  # Predicate names used in this rule
    source_resolved_id: str  # Links back to resolved rule
    confidence: float

    def to_dict(self) -> Dict[str, Any]:
        return {
            'rule_id': self.rule_id,
            'datalog_text': self.datalog_text,
            'rule_type': self.rule_type,
            'predicates_used': self.predicates_used,
            'source_resolved_id': self.source_resolved_id,
            'confidence': self.confidence
        }


@dataclass
class PredicateSignature:
    """
    Predicate signature for semantic matching.

    From paper Section 3.5:
    Sig(R_i) = {(p_j, a_j, τ_j)} where:
    - p_j is predicate name
    - a_j is arity
    - τ_j is type signature
    """
    predicate_name: str
    arity: int
    type_signature: List[str]  # e.g., ["ClientId", "Asset", "Level"]
    source_regulation_id: str
    confidence: float
    example_usage: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            'predicate_name': self.predicate_name,
            'arity': self.arity,
            'type_signature': self.type_signature,
            'source_regulation_id': self.source_regulation_id,
            'confidence': self.confidence,
            'example_usage': self.example_usage
        }

    def matches_concept(self, concept: str) -> float:
        """
        Calculate similarity between this predicate and a query concept.

        Used in two-level semantic matching.
        """
        # Simple string similarity for now
        # In practice, would use semantic embeddings
        concept_lower = concept.lower()
        pred_lower = self.predicate_name.lower()

        # Exact match
        if concept_lower == pred_lower:
            return 1.0

        # Contains match
        if concept_lower in pred_lower or pred_lower in concept_lower:
            return 0.8

        # Type signature match
        for type_name in self.type_signature:
            if concept_lower in type_name.lower() or type_name.lower() in concept_lower:
                return 0.6

        return 0.0


class DatalogRulesObject(SquirrelVerificationObject):
    """
    Verification object produced by LogicSynthesizerAgent.

    Key contribution: Builds predicate signature index Sig(R_i) for each regulation,
    enabling predicate-signature based semantic matching (paper Section 3.5).
    """

    def __init__(self,
                 datalog_rules: List[DatalogRule],
                 predicate_signatures: List[PredicateSignature],
                 regulation_id: str,
                 upstream_object: ResolvedRulesObject,
                 metadata: Dict[str, Any],
                 agent_name: str = "LogicSynthesizerAgent"):
        """
        Initialize Datalog rules object.

        Args:
            datalog_rules: Generated Datalog rules
            predicate_signatures: Extracted predicate signatures for indexing
            regulation_id: ID of the regulation these rules represent
            upstream_object: Source ResolvedRulesObject
            metadata: Additional metadata
            agent_name: Name of agent
        """
        data = {
            'datalog_rules': [rule.to_dict() for rule in datalog_rules],
            'predicate_signatures': [sig.to_dict() for sig in predicate_signatures],
            'regulation_id': regulation_id,
            'synthesis_stats': {
                'total_rules': len(datalog_rules),
                'total_predicates': len(predicate_signatures),
                'unique_predicates': len(set(sig.predicate_name for sig in predicate_signatures)),
                'avg_rule_complexity': sum(len(r.predicates_used) for r in datalog_rules) / len(datalog_rules) if datalog_rules else 0
            }
        }

        if upstream_object:
            metadata['upstream_summary'] = upstream_object.get_verification_state()
        else:
            metadata['upstream_summary'] = None  # Ensure metadata is never empty

        metadata['regulation_signature'] = {
            'regulation_id': regulation_id,
            'predicates': [sig.to_dict() for sig in predicate_signatures]
        }

        super().__init__(data, metadata, agent_name)
        self.datalog_rules = datalog_rules
        self.predicate_signatures = predicate_signatures
        self.regulation_id = regulation_id
        self.upstream_object = upstream_object

    def _perform_specific_validation(self) -> Dict[str, bool]:
        """Validate Datalog synthesis"""
        checks = {}

        # Check we have rules
        checks['has_datalog_rules'] = len(self.datalog_rules) > 0

        # Check we have predicate signatures
        checks['has_predicate_signatures'] = len(self.predicate_signatures) > 0

        # Check all rules have predicates identified
        checks['all_rules_have_predicates'] = all(
            rule.predicates_used for rule in self.datalog_rules
        )

        # Check predicate signatures have arities
        checks['signatures_have_arity'] = all(
            sig.arity > 0 for sig in self.predicate_signatures
        )

        # Basic Datalog syntax check (simplified)
        checks['datalog_syntax_valid'] = all(
            (':-' in rule.datalog_text or '.' in rule.datalog_text)
            for rule in self.datalog_rules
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
            'total_datalog_rules': len(self.datalog_rules),
            'total_predicate_signatures': len(self.predicate_signatures),
            'unique_predicates': len(set(sig.predicate_name for sig in self.predicate_signatures)),
            'regulation_id': self.regulation_id,
            'avg_confidence': sum(r.confidence for r in self.datalog_rules) / len(self.datalog_rules) if self.datalog_rules else 0.0,
            'predicate_names': list(set(sig.predicate_name for sig in self.predicate_signatures))
        }

    def query(self, predicate) -> List[DatalogRule]:
        """Query Datalog rules by predicate"""
        return [rule for rule in self.datalog_rules if predicate(rule)]

    def get_rules_by_predicate(self, predicate_name: str) -> List[DatalogRule]:
        """Get all rules that use a specific predicate"""
        return self.query(lambda r: predicate_name in r.predicates_used)

    def get_signature(self, predicate_name: str) -> PredicateSignature:
        """Get signature for a specific predicate"""
        return next((sig for sig in self.predicate_signatures if sig.predicate_name == predicate_name), None)

    def get_all_predicate_names(self) -> Set[str]:
        """Get set of all predicate names"""
        return set(sig.predicate_name for sig in self.predicate_signatures)

    def match_query_concepts(self, concepts: List[str], threshold: float = 0.5) -> List[PredicateSignature]:
        """
        Match query concepts to predicate signatures.

        Used in two-level semantic search (paper Section 3.5).

        Args:
            concepts: Extracted concepts from query
            threshold: Minimum similarity threshold

        Returns:
            List of matching predicate signatures
        """
        matches = []
        for signature in self.predicate_signatures:
            for concept in concepts:
                similarity = signature.matches_concept(concept)
                if similarity >= threshold:
                    matches.append((signature, similarity))
                    break

        # Sort by similarity and return signatures
        matches.sort(key=lambda x: x[1], reverse=True)
        return [sig for sig, _ in matches]

    def to_datalog_program(self) -> str:
        """
        Generate complete Datalog program.

        Returns executable Datalog that can be fed to Soufflé.
        """
        lines = [
            f"// Generated Datalog for regulation: {self.regulation_id}",
            f"// Total rules: {len(self.datalog_rules)}",
            f"// Predicates: {', '.join(self.get_all_predicate_names())}",
            ""
        ]

        # Add rules
        for rule in self.datalog_rules:
            lines.append(f"// Rule: {rule.rule_id} (confidence: {rule.confidence:.2f})")
            lines.append(rule.datalog_text)
            lines.append("")

        return "\n".join(lines)

    def _generate_squirrel_class(self) -> str:
        """Generate Squirrel class"""
        return """
class DatalogRulesResult {
    constructor(rules, signatures, regulation_id, metadata) {
        this.rules = rules;
        this.signatures = signatures;
        this.regulation_id = regulation_id;
        this.metadata = metadata;
    }

    function get_provenance(rule_id) {
        local rule = this.find_rule(rule_id);
        if (rule) {
            return {
                source_resolved_id: rule.source_resolved_id,
                predicates_used: rule.predicates_used,
                confidence: rule.confidence
            };
        }
        return null;
    }

    function find_rule(rule_id) {
        foreach (rule in this.rules) {
            if (rule.rule_id == rule_id) {
                return rule;
            }
        }
        return null;
    }

    function get_signature(predicate_name) {
        foreach (sig in this.signatures) {
            if (sig.predicate_name == predicate_name) {
                return sig;
            }
        }
        return null;
    }

    function validate() {
        return this.rules.len() > 0 &&
               this.signatures.len() > 0 &&
               this.check_datalog_syntax();
    }

    function check_datalog_syntax() {
        // Simplified syntax check
        foreach (rule in this.rules) {
            if (!rule.datalog_text.contains(":-") && !rule.datalog_text.contains(".")) {
                return false;
            }
        }
        return true;
    }

    function query(predicate) {
        return this.rules.filter(predicate);
    }

    function get_rules_by_predicate(predicate_name) {
        local result = [];
        foreach (rule in this.rules) {
            if (rule.predicates_used.contains(predicate_name)) {
                result.append(rule);
            }
        }
        return result;
    }

    function get_verification_state() {
        return {
            rule_count: this.rules.len(),
            predicate_count: this.signatures.len(),
            regulation_id: this.regulation_id,
            synthesis_valid: this.validate()
        };
    }

    function to_datalog_program() {
        local program = "// Regulation: " + this.regulation_id + "\\n\\n";
        foreach (rule in this.rules) {
            program += "// " + rule.rule_id + "\\n";
            program += rule.datalog_text + "\\n\\n";
        }
        return program;
    }
}
"""

    def _generate_squirrel_instance(self) -> str:
        """Generate instance creation code"""
        summary = self._get_data_summary()
        predicate_names = ', '.join(list(summary['predicate_names'])[:5])
        return f"""
// Create Datalog rules result
local datalog_result = DatalogRulesResult(
    {len(self.datalog_rules)},
    {len(self.predicate_signatures)},
    "{self.regulation_id}",
    {{
        avg_confidence: {summary['avg_confidence']:.2f},
        unique_predicates: {summary['unique_predicates']}
    }}
);

// Audit trail
print("=== Datalog Synthesis Results ===");
print("Regulation: " + datalog_result.regulation_id);
print("Total Datalog rules: " + datalog_result.rules.len());
print("Predicate signatures: " + datalog_result.signatures.len());
print("Predicates: {predicate_names}...");
print("Validation: " + (datalog_result.validate() ? "PASS" : "FAIL"));
print("\\nExecutable Datalog program ready for Soufflé verification.");
"""

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'DatalogRulesObject':
        """Deserialize from dictionary"""
        rules = [
            DatalogRule(
                rule_id=r['rule_id'],
                datalog_text=r['datalog_text'],
                rule_type=r['rule_type'],
                predicates_used=r['predicates_used'],
                source_resolved_id=r['source_resolved_id'],
                confidence=r['confidence']
            )
            for r in data['data']['datalog_rules']
        ]

        signatures = [
            PredicateSignature(
                predicate_name=s['predicate_name'],
                arity=s['arity'],
                type_signature=s['type_signature'],
                source_regulation_id=s['source_regulation_id'],
                confidence=s['confidence'],
                example_usage=s.get('example_usage', '')
            )
            for s in data['data']['predicate_signatures']
        ]

        return cls(
            datalog_rules=rules,
            predicate_signatures=signatures,
            regulation_id=data['data']['regulation_id'],
            upstream_object=None,  # Would need separate reconstruction
            metadata=data.get('metadata', {}),
            agent_name=data.get('agent_name', 'LogicSynthesizerAgent')
        )
