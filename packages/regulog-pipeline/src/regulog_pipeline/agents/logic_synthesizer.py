"""
LogicSynthesizerAgent - Generates Datalog rules from resolved regulatory rules

From paper Section 3.4:
"LogicSynthesizerAgent generates Datalog rules with predicate signatures (used
later for query matching). Critically, the LogicSynthesizerAgent builds the
predicate signature index Sig(R_i) for each regulation during compilation,
enabling efficient runtime query-to-regulation matching."

This agent is the KEY to predicate-signature based semantic matching.
"""

from typing import Dict, List, Any, Optional
import time
import re

from .base import BaseRegulogAgent, AgentResult
from ..objects import DatalogRulesObject, ResolvedRulesObject
from ..objects.datalog_rules_object import DatalogRule, PredicateSignature as DatalogPredSig
from regulog_search import PredicateSignature, extract_predicate_signature_from_datalog

try:
    import dspy  # noqa: F401  (availability probe)
    DSPY_AVAILABLE = True
except ImportError:
    DSPY_AVAILABLE = False


class LogicSynthesizerAgent(BaseRegulogAgent):
    """
    Generates Datalog rules from aggregated regulatory rules.
    Builds predicate signature index during compilation.
    Produces DatalogRulesObject with signature metadata.

    This is the agent that creates Sig(R_i) for predicate-signature matching.
    """

    def __init__(self, agent_name: str = "LogicSynthesizerAgent", vertical: str = "financial_services"):
        super().__init__(agent_name, vertical)

        # Predicate templates for common regulatory patterns
        self.predicate_templates = {
            'suitability': [
                'client_knowledge({client_id}, {asset_class}, {level})',
                'product_risk({product_id}, {risk_level})',
                'suitable_for_client({client_id}, {product_id})',
                'unsuitable({client_id}, {product_id}, {reason})',
            ],
            'compliance': [
                'requirement_met({entity_id}, {requirement_id})',
                'violation_detected({entity_id}, {rule_id}, {reason})',
                'compliant({entity_id}, {regulation_id})',
            ],
            'transaction': [
                'transaction_valid({transaction_id})',
                'suspicious_activity({transaction_id}, {reason})',
                'transaction_limit_exceeded({account_id}, {amount})',
            ],
            'advice': [
                'provides_advice({firm_id}, {client_id}, {advice_id})',
                'advice_appropriate({advice_id})',
                'warning_provided({client_id}, {product_id})',
            ]
        }

    async def process(self,
                     resolved_rules_object: ResolvedRulesObject,
                     regulation_id: str,
                     **kwargs) -> AgentResult:
        """
        Generate Datalog rules from resolved rules.

        Args:
            resolved_rules_object: ResolvedRulesObject from ConflictResolverAgent
            regulation_id: ID of the regulation being synthesized
            **kwargs: Additional parameters

        Returns:
            AgentResult containing DatalogRulesObject with:
            - Generated Datalog rules
            - Predicate signatures for indexing
            - Verification metadata
        """
        start_time = time.time()

        # Validate input
        if not resolved_rules_object.validate():
            raise ValueError(f"Input ResolvedRulesObject failed validation: {resolved_rules_object.verification_context}")

        # Get context for synthesis
        context = await self.get_agent_context(
            f"Generate Datalog rules for {regulation_id}",
            max_tokens=1500
        )

        # Get high-confidence resolved rules
        rules_to_synthesize = resolved_rules_object.get_high_confidence_rules(threshold=0.7)

        self.logger.info(f"Synthesizing Datalog for {len(rules_to_synthesize)} rules",
                        regulation_id=regulation_id)

        # Generate Datalog rules
        datalog_rules = []
        for resolved_rule in rules_to_synthesize:
            datalog_rule = await self._synthesize_datalog_rule(resolved_rule, context)
            if datalog_rule:
                datalog_rules.append(datalog_rule)

        # Extract predicate signatures from generated Datalog
        all_datalog_text = "\n".join(rule.datalog_text for rule in datalog_rules)
        predicate_signatures = extract_predicate_signature_from_datalog(
            all_datalog_text,
            regulation_id
        )

        # Convert to DatalogPredSig format for DatalogRulesObject
        datalog_pred_sigs = [
            DatalogPredSig(
                predicate_name=sig.predicate_name,
                arity=sig.arity,
                type_signature=sig.type_signature,
                source_regulation_id=regulation_id,
                confidence=sig.confidence,
                example_usage=self._generate_example_usage(sig, datalog_rules)
            )
            for sig in predicate_signatures
        ]

        # Create DatalogRulesObject
        datalog_object = DatalogRulesObject(
            datalog_rules=datalog_rules,
            predicate_signatures=datalog_pred_sigs,
            regulation_id=regulation_id,
            upstream_object=resolved_rules_object,
            metadata={
                'synthesis_method': 'llm_generation',
                'context_used': len(context.get('patterns', [])),
                'regulation_id': regulation_id,
                'document_source': resolved_rules_object.metadata.get('document_source', 'unknown')
            },
            agent_name=self.agent_name
        )

        # Validate output
        if not datalog_object.validate():
            self.logger.warning("Generated Datalog failed validation",
                              regulation_id=regulation_id,
                              validation_checks=datalog_object.verification_context.validation_checks)

        # Calculate confidence
        confidence = self.calculate_confidence(datalog_object, context)

        result_data = {
            'datalog_object': datalog_object,
            'total_rules': len(datalog_rules),
            'total_predicates': len(datalog_pred_sigs),
            'unique_predicates': len(set(sig.predicate_name for sig in datalog_pred_sigs)),
            'validation_passed': datalog_object.verification_context.is_valid if datalog_object.verification_context else False
        }

        return self.create_result(
            result_data=result_data,
            confidence_score=confidence,
            processing_start_time=start_time,
            context_used=context,
            regulation_id=regulation_id,
            predicate_count=len(datalog_pred_sigs)
        )

    async def _synthesize_datalog_rule(self,
                                       resolved_rule,
                                       context: Dict[str, Any]) -> Optional[DatalogRule]:
        """
        Generate a Datalog rule from a resolved rule.

        In production, this would use an LLM with the context.
        For now, we use template-based generation.
        """
        rule_text = resolved_rule.rule_text.lower()

        # Identify rule category
        category = self._identify_rule_category(rule_text)

        # Generate Datalog based on category
        if category == 'suitability':
            datalog_text = self._generate_suitability_datalog(resolved_rule)
        elif category == 'compliance':
            datalog_text = self._generate_compliance_datalog(resolved_rule)
        elif category == 'transaction':
            datalog_text = self._generate_transaction_datalog(resolved_rule)
        elif category == 'advice':
            datalog_text = self._generate_advice_datalog(resolved_rule)
        else:
            datalog_text = self._generate_generic_datalog(resolved_rule)

        if not datalog_text:
            return None

        # Extract predicates used
        predicates_used = self._extract_predicates_from_text(datalog_text)

        return DatalogRule(
            rule_id=f"dl_{resolved_rule.resolved_rule_id}",
            datalog_text=datalog_text,
            rule_type='rule' if ':-' in datalog_text else 'fact',
            predicates_used=predicates_used,
            source_resolved_id=resolved_rule.resolved_rule_id,
            confidence=resolved_rule.confidence
        )

    def synthesize_template(self, rule_id: str, rule_text: str) -> Dict[str, str]:
        """Template-based Datalog skeleton for one rule (no LLM).

        Returns ``{"category", "datalog"}``. The templates are generic
        skeletons keyed on the rule's category; a reviewed encoding still has
        to be written (by a person, or by an LLM and then reviewed).
        """
        from types import SimpleNamespace

        rule = SimpleNamespace(resolved_rule_id=rule_id, rule_text=rule_text)
        category = self._identify_rule_category(rule_text.lower())
        generate = {
            "suitability": self._generate_suitability_datalog,
            "compliance": self._generate_compliance_datalog,
            "transaction": self._generate_transaction_datalog,
            "advice": self._generate_advice_datalog,
        }.get(category, self._generate_generic_datalog)
        return {"category": category, "datalog": generate(rule)}

    def _identify_rule_category(self, rule_text: str) -> str:
        """Identify the category of a rule for template selection"""
        if any(word in rule_text for word in ['suitable', 'appropriate', 'knowledge', 'experience']):
            return 'suitability'
        elif any(word in rule_text for word in ['comply', 'compliant', 'requirement', 'must']):
            return 'compliance'
        elif any(word in rule_text for word in ['transaction', 'trade', 'suspicious', 'aml']):
            return 'transaction'
        elif any(word in rule_text for word in ['advice', 'recommend', 'guidance']):
            return 'advice'
        else:
            return 'generic'

    def _generate_suitability_datalog(self, rule) -> str:
        """Generate Datalog for suitability rules"""
        return f"""
% Suitability rule: {rule.resolved_rule_id}
% {rule.rule_text[:80]}...

% Client knowledge check
client_knowledge(ClientId, ProductType, Level) :-
    client_profile(ClientId, _, _),
    knowledge_assessment(ClientId, ProductType, Level).

% Product risk assessment
product_risk(ProductId, RiskLevel) :-
    product_info(ProductId, _, RiskLevel).

% Suitability determination
unsuitable(ClientId, ProductId, "knowledge_insufficient") :-
    client_knowledge(ClientId, ProductType, "novice"),
    product_risk(ProductId, "high"),
    product_type(ProductId, ProductType).

unsuitable(ClientId, ProductId, "risk_mismatch") :-
    client_risk_tolerance(ClientId, ClientRisk),
    product_risk(ProductId, ProductRisk),
    risk_mismatch(ClientRisk, ProductRisk).

suitable(ClientId, ProductId) :-
    client_profile(ClientId, _, _),
    product_info(ProductId, _, _),
    !unsuitable(ClientId, ProductId, _).
""".strip()

    def _generate_compliance_datalog(self, rule) -> str:
        """Generate Datalog for compliance rules"""
        return f"""
% Compliance rule: {rule.resolved_rule_id}
% {rule.rule_text[:80]}...

requirement_defined("{rule.resolved_rule_id}").

requirement_met(EntityId, "{rule.resolved_rule_id}") :-
    entity_status(EntityId, Status),
    status_satisfies_requirement(Status, "{rule.resolved_rule_id}").

violation(EntityId, "{rule.resolved_rule_id}", Reason) :-
    entity_exists(EntityId),
    requirement_defined("{rule.resolved_rule_id}"),
    !requirement_met(EntityId, "{rule.resolved_rule_id}"),
    violation_reason(EntityId, "{rule.resolved_rule_id}", Reason).

compliant(EntityId) :-
    entity_exists(EntityId),
    requirement_defined(ReqId),
    requirement_met(EntityId, ReqId).
""".strip()

    def _generate_transaction_datalog(self, rule) -> str:
        """Generate Datalog for transaction rules"""
        return f"""
% Transaction rule: {rule.resolved_rule_id}
% {rule.rule_text[:80]}...

transaction_valid(TxId) :-
    transaction(TxId, _, _, Amount),
    account_limit(AccountId, Limit),
    transaction_account(TxId, AccountId),
    Amount <= Limit.

suspicious_transaction(TxId, "unusual_pattern") :-
    transaction(TxId, _, _, Amount),
    transaction_account(TxId, AccountId),
    account_average(AccountId, AvgAmount),
    Amount > AvgAmount * 10.

flagged_for_review(TxId) :-
    suspicious_transaction(TxId, _).
""".strip()

    def _generate_advice_datalog(self, rule) -> str:
        """Generate Datalog for advice rules"""
        return f"""
% Advice rule: {rule.resolved_rule_id}
% {rule.rule_text[:80]}...

provides_advice(FirmId, ClientId, AdviceId) :-
    firm(FirmId),
    client(ClientId),
    advice_record(AdviceId, FirmId, ClientId).

advice_appropriate(AdviceId) :-
    provides_advice(FirmId, ClientId, AdviceId),
    advice_content(AdviceId, ProductId),
    suitable(ClientId, ProductId).

warning_required(ClientId, ProductId) :-
    product_risk(ProductId, "high"),
    client_knowledge(ClientId, _, Level),
    insufficient_knowledge(Level).

advice_compliant(AdviceId) :-
    advice_appropriate(AdviceId),
    warning_provided_if_needed(AdviceId).
""".strip()

    def _generate_generic_datalog(self, rule) -> str:
        """Generate generic Datalog for unclassified rules"""
        rule_id_safe = re.sub(r'[^a-zA-Z0-9_]', '_', rule.resolved_rule_id)
        return f"""
% Generic rule: {rule.resolved_rule_id}
% {rule.rule_text[:80]}...

rule_applies("{rule_id_safe}", EntityId) :-
    entity(EntityId),
    rule_condition_met("{rule_id_safe}", EntityId).

compliant_with_{rule_id_safe}(EntityId) :-
    rule_applies("{rule_id_safe}", EntityId),
    requirements_satisfied(EntityId, "{rule_id_safe}").
""".strip()

    def _extract_predicates_from_text(self, datalog_text: str) -> List[str]:
        """Extract predicate names from Datalog text"""
        # Match predicate names: word followed by (
        pattern = r'(\w+)\s*\('
        matches = re.findall(pattern, datalog_text)

        # Filter out comments and deduplicate
        predicates = []
        for match in matches:
            if match and match[0].islower() and match not in predicates:
                predicates.append(match)

        return predicates

    def _generate_example_usage(self,
                                signature: PredicateSignature,
                                datalog_rules: List[DatalogRule]) -> str:
        """Generate example usage for a predicate"""
        # Find first rule that uses this predicate
        for rule in datalog_rules:
            if signature.predicate_name in rule.predicates_used:
                # Extract the line containing this predicate
                lines = rule.datalog_text.split('\n')
                for line in lines:
                    if signature.predicate_name in line and not line.strip().startswith('%'):
                        return line.strip()

        # Default example
        args = ', '.join(['_'] * signature.arity)
        return f"{signature.predicate_name}({args})"

    def assess_result_completeness(self, result: Any) -> float:
        """Assess completeness of Datalog generation"""
        if not isinstance(result, DatalogRulesObject):
            return 0.0

        score = 0.0

        # Check if we have rules
        if len(result.datalog_rules) > 0:
            score += 0.3

        # Check if we have predicate signatures
        if len(result.predicate_signatures) > 0:
            score += 0.3

        # Check if validation passed
        if result.verification_context and result.verification_context.is_valid:
            score += 0.4

        return score


# Integration helper functions

def build_regulation_signature_from_datalog_object(datalog_obj: DatalogRulesObject):
    """
    Build a RegulationSignature from a DatalogRulesObject for indexing.

    This is called after LogicSynthesizerAgent to build the index.
    """
    from regulog_search import RegulationSignature, PredicateSignature as VerifPredSig

    # Convert DatalogRulesObject predicate signatures to verification format
    pred_signatures = []
    for datalog_sig in datalog_obj.predicate_signatures:
        pred_sig = VerifPredSig(
            predicate_name=datalog_sig.predicate_name,
            arity=datalog_sig.arity,
            type_signature=datalog_sig.type_signature,
            source_regulation=datalog_obj.regulation_id,
            confidence=datalog_sig.confidence,
            example_usage=datalog_sig.example_usage,
            semantic_tags=[]  # Could be enhanced
        )
        pred_signatures.append(pred_sig)

    return RegulationSignature(
        regulation_id=datalog_obj.regulation_id,
        predicates=pred_signatures,
        document_source=datalog_obj.metadata.get('document_source', 'unknown'),
        metadata=datalog_obj.metadata
    )
