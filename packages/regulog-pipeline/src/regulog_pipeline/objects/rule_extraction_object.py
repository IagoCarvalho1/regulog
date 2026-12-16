"""
RuleExtractionObject - Output from PDFProcessorAgent

Represents extracted rules from regulatory PDFs with provenance tracking.
Enables downstream agents to query high-confidence rules and their sources.
"""

from typing import Dict, List, Any
from dataclasses import dataclass
from .verification_object import SquirrelVerificationObject


@dataclass
class ExtractedRule:
    """Single extracted rule with metadata"""
    rule_id: str
    rule_text: str
    rule_type: str  # mandatory, recommendation, prohibition, etc.
    confidence: float
    source_document: str
    page_number: int
    section_id: str
    modal_verb: str  # must, should, may
    entities: List[str] = None  # Entities mentioned in rule
    conditions: List[str] = None  # Conditions for rule applicability
    dependencies: List[str] = None  # IDs of related rules
    is_principle: bool = False
    jurisdiction_type: str = "rule_based"
    evidence_indicators: List[str] = None

    def __post_init__(self):
        if self.entities is None:
            self.entities = []
        if self.conditions is None:
            self.conditions = []
        if self.dependencies is None:
            self.dependencies = []
        if self.evidence_indicators is None:
            self.evidence_indicators = []

    def to_dict(self) -> Dict[str, Any]:
        return {
            'rule_id': self.rule_id,
            'rule_text': self.rule_text,
            'rule_type': self.rule_type,
            'confidence': self.confidence,
            'source_document': self.source_document,
            'page_number': self.page_number,
            'section_id': self.section_id,
            'modal_verb': self.modal_verb,
            'entities': self.entities,
            'conditions': self.conditions,
            'dependencies': self.dependencies,
            'is_principle': self.is_principle,
            'jurisdiction_type': self.jurisdiction_type,
            'evidence_indicators': self.evidence_indicators,
        }


class RuleExtractionObject(SquirrelVerificationObject):
    """
    Verification object produced by PDFProcessorAgent.

    Example from paper Section 3.3.5:
    ```python
    # Downstream agent queries this object
    result = pdf_processor_output
    state = result.get_verification_state()
    if state['verification_context']['is_valid']:
        high_conf = result.query(lambda r: r.confidence > 0.8)
    ```
    """

    def __init__(self,
                 rules: List[ExtractedRule],
                 metadata: Dict[str, Any] = None,
                 agent_name: str = "PDFProcessorAgent",
                 document_metadata: Dict[str, Any] = None):
        """
        Initialize rule extraction object.

        Args:
            rules: List of extracted rules
            metadata: Metadata about source document (alias for document_metadata)
            agent_name: Name of agent that produced this
            document_metadata: Metadata about source document (alternative to metadata)
        """
        # Support both 'metadata' and 'document_metadata' parameter names
        doc_meta = document_metadata if document_metadata is not None else (metadata or {})

        data = {
            'rules': [rule.to_dict() for rule in rules],
            'rule_count': len(rules)
        }

        full_metadata = {
            'document_metadata': doc_meta,
            'provenance': self._build_rule_provenance(rules)
        }

        super().__init__(data, full_metadata, agent_name)
        self.rules = rules

    def _build_rule_provenance(self, rules: List[ExtractedRule]) -> Dict[str, Dict[str, Any]]:
        """Build provenance map for all rules"""
        provenance = {}
        for rule in rules:
            provenance[rule.rule_id] = {
                'source_document': rule.source_document,
                'page_number': rule.page_number,
                'section_id': rule.section_id,
                'confidence': rule.confidence,
                'extraction_method': 'llm_extraction'
            }
        return provenance

    def _perform_specific_validation(self) -> Dict[str, bool]:
        """Validate rule extraction quality"""
        checks = {}

        # Check rule count
        checks['has_rules'] = len(self.rules) > 0

        # Check all rules have IDs
        checks['all_rules_have_ids'] = all(rule.rule_id for rule in self.rules)

        # Check all rules have sources
        checks['all_rules_have_sources'] = all(
            rule.source_document and rule.page_number > 0
            for rule in self.rules
        )

        # Check confidence scores are reasonable
        checks['confidence_scores_valid'] = all(
            0.0 <= rule.confidence <= 1.0
            for rule in self.rules
        )

        # Check for duplicate rule IDs
        rule_ids = [rule.rule_id for rule in self.rules]
        checks['no_duplicate_ids'] = len(rule_ids) == len(set(rule_ids))

        return checks

    def _get_data_summary(self) -> Dict[str, Any]:
        """Generate summary for verification state"""
        return {
            'total_rules': len(self.rules),
            'high_confidence_rules': sum(1 for r in self.rules if r.confidence > 0.8),
            'rule_types': list(set(r.rule_type for r in self.rules)),
            'avg_confidence': sum(r.confidence for r in self.rules) / len(self.rules) if self.rules else 0.0
        }

    def query(self, predicate) -> List[ExtractedRule]:
        """
        Query rules by predicate.

        Example:
            high_conf = obj.query(lambda r: r.confidence > 0.8)
            mandatory = obj.query(lambda r: r.modal_verb == "must")
        """
        return [rule for rule in self.rules if predicate(rule)]

    def get_rules_by_confidence(self, min_confidence: float = 0.8) -> List[ExtractedRule]:
        """Convenience method to get high-confidence rules"""
        return self.query(lambda r: r.confidence >= min_confidence)

    def get_rules_by_type(self, rule_type: str) -> List[ExtractedRule]:
        """Get rules of specific type"""
        return self.query(lambda r: r.rule_type == rule_type)

    def all_have_sources(self) -> bool:
        """Check if all rules have source information"""
        return all(rule.source_document for rule in self.rules)

    def _generate_squirrel_class(self) -> str:
        """Generate Squirrel class for this object"""
        return """
class RuleExtractionResult {
    constructor(rules, metadata) {
        this.rules = rules;
        this.metadata = metadata;
    }

    function get_provenance(rule_id) {
        return this.metadata.sources[rule_id];
    }

    function validate() {
        return this.rules.len() > 0 &&
            this.all_have_sources();
    }

    function all_have_sources() {
        foreach (rule in this.rules) {
            if (!rule.source_document) {
                return false;
            }
        }
        return true;
    }

    function query(predicate) {
        return this.rules.filter(predicate);
    }

    function get_verification_state() {
        return {
            rule_count: this.rules.len(),
            confidence_scores: this.metadata.scores,
            extraction_valid: this.validate()
        };
    }
}
"""

    def _generate_squirrel_instance(self) -> str:
        """Generate instance creation code"""
        return f"""
// Create rule extraction result
local extraction_result = RuleExtractionResult(
    {len(self.rules)},  // rule count
    {{
        document: "{self.metadata.get('document_metadata', {}).get('name', 'unknown')}",
        avg_confidence: {self._get_data_summary()['avg_confidence']:.2f}
    }}
);

// Audit trail
print("=== Rule Extraction Results ===");
print("Total rules extracted: " + extraction_result.rules.len());
print("High confidence rules: " + extraction_result.query(function(r) {{ return r.confidence > 0.8; }}).len());
print("Validation: " + (extraction_result.validate() ? "PASS" : "FAIL"));
"""

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'RuleExtractionObject':
        """Deserialize from dictionary"""
        rules = [
            ExtractedRule(
                rule_id=r['rule_id'],
                rule_text=r['rule_text'],
                rule_type=r['rule_type'],
                confidence=r['confidence'],
                source_document=r['source_document'],
                page_number=r['page_number'],
                section_id=r['section_id'],
                modal_verb=r['modal_verb'],
                dependencies=r.get('dependencies', []),
                is_principle=r.get('is_principle', False),
                jurisdiction_type=r.get('jurisdiction_type', 'rule_based'),
                evidence_indicators=r.get('evidence_indicators', []),
            )
            for r in data['data']['rules']
        ]

        return cls(
            rules=rules,
            document_metadata=data['metadata'].get('document_metadata', {}),
            agent_name=data.get('agent_name', 'PDFProcessorAgent')
        )
