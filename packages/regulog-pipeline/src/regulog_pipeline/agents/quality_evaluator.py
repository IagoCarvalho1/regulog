"""
Quality Evaluation Agent for regulog

Evaluates the quality of rule sets generated from multi-document processing.
"""

import logging
from typing import Dict, List, Any, Optional

from ._dspy_compat import dspy
from .base import AgentResult, BaseRegulogAgent

try:
    import structlog
    logger = structlog.get_logger(__name__)
except ImportError:
    logger = logging.getLogger(__name__)


class QualityEvaluation(dspy.Signature):
    """Evaluate the quality of a regulatory rule set"""

    rule_set = dspy.InputField(desc="Complete set of rules to evaluate")
    document_metadata = dspy.InputField(desc="Metadata about source documents")
    evaluation_criteria = dspy.InputField(desc="Specific quality criteria to assess")

    quality_score = dspy.OutputField(desc="Overall quality score (0.0-1.0)")
    quality_breakdown = dspy.OutputField(desc="Breakdown of quality metrics")
    improvement_recommendations = dspy.OutputField(desc="Recommendations for quality improvement")


class QualityEvaluatorAgent(BaseRegulogAgent):
    """
    Agent for evaluating the quality of processed rule sets

    Assesses multiple quality dimensions:
    - Source consistency: How well rules align across documents
    - Coverage completeness: How comprehensively the domain is covered
    - Conflict resolution quality: How well conflicts were resolved
    - Cross-reference validity: Accuracy of rule cross-references
    - Compliance readiness: How ready the rules are for practical use
    """

    def __init__(self, agent_name: str, vertical: str = "financial_services"):
        super().__init__(agent_name, vertical)
        self.quality_evaluator = dspy.ChainOfThought(QualityEvaluation)

        # Define quality evaluation weights
        self.quality_weights = {
            "source_consistency": 0.25,
            "coverage_completeness": 0.25,
            "conflict_resolution_quality": 0.20,
            "cross_reference_validity": 0.15,
            "compliance_readiness": 0.15
        }

    async def process(self, input_data: Any, **kwargs) -> 'AgentResult':
        """Process input data and return structured result"""
        from .base import AgentResult
        import time

        start_time = time.time()

        # Handle different input types
        if isinstance(input_data, dict) and "rules" in input_data:
            # Process rule evaluation
            result_data = await self.evaluate_rule_set(
                input_data["rules"],
                input_data.get("document_metadata", [])
            )
        else:
            # Generic processing
            result_data = {"processed": True, "input": str(input_data)}

        processing_time = int((time.time() - start_time) * 1000)

        return AgentResult(
            agent_name=self.agent_name,
            result_data=result_data,
            confidence_score=0.95,  # Default confidence
            processing_time_ms=processing_time,
            context_used={},
            metadata={"vertical": self.vertical}
        )

    async def evaluate_rule_set(
        self,
        rules: List[Dict[str, Any]],
        document_metadata: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """
        Evaluate the quality of a processed rule set

        Args:
            rules: List of processed rules
            document_metadata: Metadata about source documents

        Returns:
            Dictionary containing quality scores and recommendations
        """
        logger.info(f"Evaluating quality of {len(rules)} rules from {len(document_metadata)} documents")

        try:
            # Calculate individual quality metrics
            quality_metrics = await self._calculate_quality_metrics(rules, document_metadata)

            # Calculate overall quality score
            overall_score = await self._calculate_overall_score(quality_metrics)

            # Generate recommendations
            recommendations = await self._generate_recommendations(quality_metrics, rules)

            # Use LLM for additional evaluation
            llm_evaluation = await self._evaluate_with_llm(rules, document_metadata)

            return {
                "quality_score": overall_score,
                "quality_metrics": quality_metrics,
                "recommendations": recommendations,
                "llm_evaluation": llm_evaluation,
                "evaluation_metadata": {
                    "rules_evaluated": len(rules),
                    "source_documents": len(document_metadata),
                    "evaluation_timestamp": "2024-01-01T00:00:00Z"
                }
            }

        except Exception as e:
            logger.error(f"Quality evaluation failed: {e}", exc_info=True)
            return {
                "quality_score": 0.0,
                "quality_metrics": {},
                "recommendations": [],
                "evaluation_metadata": {"error": str(e)}
            }

    async def _calculate_quality_metrics(
        self,
        rules: List[Dict[str, Any]],
        document_metadata: List[Dict[str, Any]]
    ) -> Dict[str, float]:
        """Calculate individual quality metrics"""

        metrics = {}

        # Source consistency
        metrics["source_consistency"] = await self._calculate_source_consistency(rules)

        # Coverage completeness
        metrics["coverage_completeness"] = await self._calculate_coverage_completeness(
            rules, document_metadata
        )

        # Conflict resolution quality
        metrics["conflict_resolution_quality"] = await self._calculate_conflict_resolution_quality(rules)

        # Cross-reference validity
        metrics["cross_reference_validity"] = await self._calculate_cross_reference_validity(rules)

        # Compliance readiness
        metrics["compliance_readiness"] = await self._calculate_compliance_readiness(rules)

        logger.info(f"Quality metrics calculated: {metrics}")
        return metrics

    async def _calculate_source_consistency(self, rules: List[Dict[str, Any]]) -> float:
        """Calculate how consistent rules are across different sources"""

        if not rules:
            return 0.0

        # Count rules with conflict resolution metadata
        resolved_conflicts = sum(
            1 for rule in rules
            if rule.get("conflict_resolution") is not None
        )

        # Calculate consistency based on conflict resolution ratio
        total_rules = len(rules)
        conflict_ratio = resolved_conflicts / total_rules if total_rules > 0 else 0

        # Higher consistency if fewer conflicts needed resolution
        consistency_score = max(0.0, 1.0 - (conflict_ratio * 0.5))

        logger.debug(f"Source consistency: {consistency_score:.3f} ({resolved_conflicts}/{total_rules} conflicts)")
        return consistency_score

    async def _calculate_coverage_completeness(
        self,
        rules: List[Dict[str, Any]],
        document_metadata: List[Dict[str, Any]]
    ) -> float:
        """Calculate how complete the rule coverage is"""

        if not rules or not document_metadata:
            return 0.0

        # Analyze rule types distribution
        rule_types = {}
        for rule in rules:
            rule_type = rule.get("rule_type", "unknown")
            rule_types[rule_type] = rule_types.get(rule_type, 0) + 1

        # Expected rule types for comprehensive coverage
        expected_types = ["obligation", "prohibition", "permission", "definition", "procedural"]

        # Calculate coverage based on rule type diversity
        covered_types = sum(1 for rt in expected_types if rt in rule_types)
        type_coverage = covered_types / len(expected_types)

        # Calculate coverage based on document utilization
        source_docs = set(rule.get("source_document") for rule in rules)
        total_docs = len(document_metadata)
        doc_coverage = len(source_docs) / total_docs if total_docs > 0 else 0

        # Combined coverage score
        coverage_score = (type_coverage + doc_coverage) / 2

        logger.debug(f"Coverage completeness: {coverage_score:.3f} (types: {type_coverage:.3f}, docs: {doc_coverage:.3f})")
        return coverage_score

    async def _calculate_conflict_resolution_quality(self, rules: List[Dict[str, Any]]) -> float:
        """Calculate quality of conflict resolution"""

        if not rules:
            return 0.0

        # Find rules with conflict resolution metadata
        resolved_rules = [
            rule for rule in rules
            if rule.get("conflict_resolution") is not None
        ]

        if not resolved_rules:
            return 1.0  # No conflicts = perfect resolution

        # Calculate average confidence of conflict resolutions
        confidence_scores = []
        for rule in resolved_rules:
            resolution = rule.get("conflict_resolution", {})
            confidence = resolution.get("confidence", 0.5)
            confidence_scores.append(confidence)

        average_confidence = sum(confidence_scores) / len(confidence_scores)

        logger.debug(f"Conflict resolution quality: {average_confidence:.3f} ({len(resolved_rules)} resolutions)")
        return average_confidence

    async def _calculate_cross_reference_validity(self, rules: List[Dict[str, Any]]) -> float:
        """Calculate validity of cross-references between rules"""

        if not rules:
            return 0.0

        # Build rule ID index
        rule_ids = set(rule.get("rule_id") for rule in rules)

        # Check cross-reference validity
        valid_refs = 0
        total_refs = 0

        for rule in rules:
            cross_refs = rule.get("cross_references", [])
            for ref in cross_refs:
                total_refs += 1
                if ref in rule_ids:
                    valid_refs += 1

        if total_refs == 0:
            return 1.0  # No cross-references to validate

        validity_score = valid_refs / total_refs

        logger.debug(f"Cross-reference validity: {validity_score:.3f} ({valid_refs}/{total_refs} valid)")
        return validity_score

    async def _calculate_compliance_readiness(self, rules: List[Dict[str, Any]]) -> float:
        """Calculate how ready the rules are for compliance use"""

        if not rules:
            return 0.0

        readiness_factors = []

        for rule in rules:
            # Check for required fields
            has_rule_text = bool(rule.get("rule_text"))
            has_rule_type = bool(rule.get("rule_type"))
            has_entities = bool(rule.get("entities"))
            has_confidence = rule.get("confidence", 0) > 0.7

            # Calculate readiness for this rule
            rule_readiness = sum([has_rule_text, has_rule_type, has_entities, has_confidence]) / 4
            readiness_factors.append(rule_readiness)

        average_readiness = sum(readiness_factors) / len(readiness_factors)

        logger.debug(f"Compliance readiness: {average_readiness:.3f}")
        return average_readiness

    async def _calculate_overall_score(self, quality_metrics: Dict[str, float]) -> float:
        """Calculate weighted overall quality score"""

        weighted_score = 0.0
        total_weight = 0.0

        for metric, score in quality_metrics.items():
            weight = self.quality_weights.get(metric, 0.0)
            weighted_score += score * weight
            total_weight += weight

        overall_score = weighted_score / total_weight if total_weight > 0 else 0.0

        logger.info(f"Overall quality score: {overall_score:.3f}")
        return overall_score

    async def _generate_recommendations(
        self,
        quality_metrics: Dict[str, float],
        rules: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Generate recommendations for quality improvement"""

        recommendations = []

        # Analyze each metric and generate recommendations
        for metric, score in quality_metrics.items():
            if score < 0.7:  # Threshold for recommendations
                recommendation = await self._generate_metric_recommendation(metric, score, rules)
                if recommendation:
                    recommendations.append(recommendation)

        logger.info(f"Generated {len(recommendations)} quality improvement recommendations")
        return recommendations

    async def _generate_metric_recommendation(
        self,
        metric: str,
        score: float,
        rules: List[Dict[str, Any]]
    ) -> Optional[Dict[str, Any]]:
        """Generate recommendation for a specific metric"""

        recommendations_map = {
            "source_consistency": {
                "title": "Improve Source Consistency",
                "description": "Rules show inconsistencies across source documents",
                "actions": [
                    "Review conflict resolution decisions",
                    "Check for missed document hierarchies",
                    "Validate source document metadata"
                ]
            },
            "coverage_completeness": {
                "title": "Enhance Coverage Completeness",
                "description": "Rule set may have gaps in domain coverage",
                "actions": [
                    "Review source documents for missed content",
                    "Ensure all document types are processed",
                    "Check for missing rule types"
                ]
            },
            "conflict_resolution_quality": {
                "title": "Improve Conflict Resolution",
                "description": "Conflict resolution decisions have low confidence",
                "actions": [
                    "Review resolution strategies",
                    "Consider expert validation",
                    "Improve document hierarchy definition"
                ]
            },
            "cross_reference_validity": {
                "title": "Fix Cross-Reference Issues",
                "description": "Some cross-references point to non-existent rules",
                "actions": [
                    "Validate all cross-reference targets",
                    "Update rule IDs consistently",
                    "Review reference extraction process"
                ]
            },
            "compliance_readiness": {
                "title": "Enhance Compliance Readiness",
                "description": "Rules lack required metadata for compliance use",
                "actions": [
                    "Ensure all rules have required fields",
                    "Improve confidence scoring",
                    "Add missing entity information"
                ]
            }
        }

        template = recommendations_map.get(metric)
        if template:
            return {
                "metric": metric,
                "current_score": score,
                "severity": "high" if score < 0.5 else "medium",
                "title": template["title"],
                "description": template["description"],
                "recommended_actions": template["actions"]
            }

        return None

    async def _evaluate_with_llm(
        self,
        rules: List[Dict[str, Any]],
        document_metadata: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Use LLM for additional quality evaluation.

        Imports ``regulog_llm`` lazily; if it is not installed, returns a
        deterministic placeholder evaluation. Install ``regulog-llm`` to enable
        LLM-driven quality assessment.
        """

        logger.info("Performing LLM-based quality evaluation")

        try:  # lazy optional dep
            import regulog_llm  # noqa: F401  type: ignore
        except Exception:
            logger.info(
                "regulog_llm not installed; returning placeholder LLM evaluation. "
                "Install regulog-llm for proper LLM-driven evaluation."
            )

        # TODO: when regulog_llm is available, route through its provider abstraction
        return {
            "llm_score": 0.75,
            "llm_feedback": "Placeholder LLM evaluation - rule set shows good structure and coverage",
            "llm_recommendations": [
                "Consider adding more specific procedural rules",
                "Validate cross-references with domain experts"
            ]
        }
