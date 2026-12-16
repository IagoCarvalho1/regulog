"""
Rule Aggregation Agent for regulog

Aggregates rules from multiple documents and detects potential conflicts.
Uses compositional verification by querying upstream RuleExtractionObjects.
Returns AggregatedRulesObject for downstream processing.
"""

import logging
from typing import Dict, List, Any, Tuple
import time

from ._dspy_compat import dspy
from .base import AgentResult, BaseRegulogAgent
from ..objects import RuleExtractionObject, AggregatedRulesObject, AggregatedRule, RuleConflict

try:
    import structlog
    logger = structlog.get_logger(__name__)
except ImportError:
    logger = logging.getLogger(__name__)


class RuleAggregation(dspy.Signature):
    """Aggregate rules from multiple documents and detect conflicts"""

    document_rules = dspy.InputField(desc="Rules extracted from multiple documents")
    document_metadata = dspy.InputField(desc="Metadata for each source document")
    aggregation_context = dspy.InputField(desc="Context for rule aggregation strategy")

    aggregated_rules = dspy.OutputField(desc="Unified set of aggregated rules")
    potential_conflicts = dspy.OutputField(desc="Detected conflicts between rules")
    aggregation_notes = dspy.OutputField(desc="Notes about the aggregation process")


class RuleAggregatorAgent(BaseRegulogAgent):
    """
    Agent for aggregating rules from multiple documents

    Combines rules from different regulatory documents, identifies overlaps,
    and detects potential conflicts that need resolution.
    """

    def __init__(self, agent_name: str, vertical: str = "financial_services"):
        super().__init__(agent_name, vertical)
        self.rule_aggregator = dspy.ChainOfThought(RuleAggregation)

    async def process(self, input_data: Any, **kwargs) -> 'AgentResult':
        """
        Process input data and return AggregatedRulesObject.

        Args:
            input_data: Either list of RuleExtractionObjects or dict with extraction objects

        Returns:
            AgentResult containing AggregatedRulesObject for compositional verification
        """
        from .base import AgentResult

        start_time = time.time()

        # Handle different input types
        if isinstance(input_data, list) and all(isinstance(obj, RuleExtractionObject) for obj in input_data):
            # Direct list of RuleExtractionObjects
            aggregated_object = await self.aggregate_from_extraction_objects(input_data)
        elif isinstance(input_data, dict) and "extraction_objects" in input_data:
            # Dictionary with extraction objects
            extraction_objects = input_data["extraction_objects"]
            aggregated_object = await self.aggregate_from_extraction_objects(extraction_objects)
        elif isinstance(input_data, dict) and "document_rules" in input_data:
            # Legacy dict format - convert to objects first
            logger.warning("Received legacy dict format, converting to objects")
            aggregated_object = await self.aggregate_rules(
                input_data["document_rules"],
                input_data.get("document_metadata", [])
            )
        else:
            # Empty aggregation
            aggregated_object = AggregatedRulesObject(
                aggregated_rules=[],
                conflicts=[],
                upstream_objects=[],
                metadata={"input": str(input_data)},
                agent_name=self.agent_name
            )

        # Calculate confidence
        confidence = self._calculate_aggregation_confidence(aggregated_object)

        result_data = {
            'aggregated_object': aggregated_object,
            'rules_count': len(aggregated_object.aggregated_rules),
            'conflicts_count': len(aggregated_object.conflicts),
            'validation_passed': aggregated_object.validate(),
            'high_severity_conflicts': len(aggregated_object.get_conflicts_by_severity('high'))
        }

        processing_time = int((time.time() - start_time) * 1000)

        return AgentResult(
            agent_name=self.agent_name,
            result_data=result_data,
            confidence_score=confidence,
            processing_time_ms=processing_time,
            context_used={},
            metadata={"vertical": self.vertical}
        )

    async def aggregate_from_extraction_objects(
        self,
        extraction_objects: List[RuleExtractionObject]
    ) -> AggregatedRulesObject:
        """
        Aggregate rules from multiple RuleExtractionObjects.

        This implements compositional verification by querying upstream objects.

        Args:
            extraction_objects: List of RuleExtractionObjects from PDFProcessorAgent

        Returns:
            AggregatedRulesObject with aggregated rules and conflicts
        """
        logger.info(f"Aggregating from {len(extraction_objects)} extraction objects")

        # Query upstream objects for high-confidence rules (compositional verification)
        reliable_rules = []
        for extraction_obj in extraction_objects:
            # Check verification state (compositional query)
            state = extraction_obj.get_verification_state()
            if state['verification_context']['is_valid']:
                # Query for high-confidence rules
                high_conf_rules = extraction_obj.query(lambda r: r.confidence > 0.7)
                reliable_rules.extend(high_conf_rules)
                logger.info(f"Found {len(high_conf_rules)} high-confidence rules from {extraction_obj.metadata.get('document_id')}")
            else:
                logger.warning(f"Extraction object failed validation: {extraction_obj.metadata.get('document_id')}")

        # Convert ExtractedRules to AggregatedRules
        aggregated_rules = []
        for i, extracted_rule in enumerate(reliable_rules):
            agg_rule = AggregatedRule(
                aggregated_rule_id=f"agg_rule_{i:04d}",
                source_rule_ids=[extracted_rule.rule_id],
                rule_text=extracted_rule.rule_text,
                rule_type=extracted_rule.rule_type,
                confidence=extracted_rule.confidence,
                source_documents=[extracted_rule.source_document],
                is_merged=False,
                merge_strategy=None
            )
            aggregated_rules.append(agg_rule)

        # Detect conflicts between rules
        conflicts = await self._detect_conflicts_from_aggregated_rules(aggregated_rules, reliable_rules)

        # Build metadata
        metadata = {
            'total_input_rules': sum(len(obj.rules) for obj in extraction_objects),
            'aggregated_rules_count': len(aggregated_rules),
            'conflicts_detected': len(conflicts),
            'source_documents': [obj.metadata.get('document_id') for obj in extraction_objects],
            'high_confidence_threshold': 0.7
        }

        # Create AggregatedRulesObject
        return AggregatedRulesObject(
            aggregated_rules=aggregated_rules,
            conflicts=conflicts,
            upstream_objects=extraction_objects,  # Store upstream objects for provenance
            metadata=metadata,
            agent_name=self.agent_name
        )

    async def aggregate_rules(
        self,
        document_rules: Dict[str, List[Dict[str, Any]]],
        document_metadata: List[Dict[str, Any]]
    ) -> AggregatedRulesObject:
        """
        Aggregate rules from multiple documents

        Args:
            document_rules: Dictionary mapping document IDs to their extracted rules
            document_metadata: List of metadata for each document

        Returns:
            Dictionary containing aggregated rules and detected conflicts
        """
        logger.info(f"Aggregating rules from {len(document_rules)} documents")

        try:
            # Prepare data for aggregation
            all_rules = []
            rule_sources = {}

            for doc_id, rules in document_rules.items():
                for rule in rules:
                    rule_id = rule.get("rule_id")
                    all_rules.append(rule)
                    rule_sources[rule_id] = doc_id

            # Perform initial conflict detection
            potential_conflicts = await self._detect_initial_conflicts(all_rules)

            # Use LLM for sophisticated aggregation
            aggregation_result = await self._aggregate_with_llm(
                document_rules, document_metadata
            )

            # Post-process aggregation results
            final_rules, refined_conflicts = await self._post_process_aggregation(
                aggregation_result, all_rules, potential_conflicts
            )

            return {
                "aggregated_rules": final_rules,
                "conflicts": refined_conflicts,
                "aggregation_metadata": {
                    "total_input_rules": len(all_rules),
                    "aggregated_rules_count": len(final_rules),
                    "conflicts_detected": len(refined_conflicts),
                    "source_documents": list(document_rules.keys())
                }
            }

        except Exception as e:
            logger.error(f"Rule aggregation failed: {e}", exc_info=True)
            return {
                "aggregated_rules": [],
                "conflicts": [],
                "aggregation_metadata": {"error": str(e)}
            }

    async def _detect_initial_conflicts(
        self, rules: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Detect initial conflicts using heuristic methods"""

        conflicts = []

        # Group rules by type and domain
        rule_groups = {}
        for rule in rules:
            key = (rule.get("rule_type"), rule.get("domain"))
            if key not in rule_groups:
                rule_groups[key] = []
            rule_groups[key].append(rule)

        # Check for conflicts within each group
        for (rule_type, domain), group_rules in rule_groups.items():
            if len(group_rules) > 1:
                # Check for textual similarity that might indicate conflicts
                for i, rule1 in enumerate(group_rules):
                    for rule2 in group_rules[i+1:]:
                        similarity = await self._calculate_rule_similarity(rule1, rule2)

                        if similarity > 0.7:  # High similarity threshold
                            # Check if they're from different sources
                            if rule1.get("source_document") != rule2.get("source_document"):
                                conflicts.append({
                                    "conflict_id": f"conflict_{len(conflicts) + 1}",
                                    "conflict_type": "high_similarity",
                                    "rule_ids": [rule1.get("rule_id"), rule2.get("rule_id")],
                                    "similarity_score": similarity,
                                    "description": "High similarity between rules from different documents"
                                })

        logger.info(f"Detected {len(conflicts)} initial conflicts")
        return conflicts

    async def _calculate_rule_similarity(
        self, rule1: Dict[str, Any], rule2: Dict[str, Any]
    ) -> float:
        """Calculate similarity between two rules"""
        # TODO: Implement proper semantic similarity calculation
        # For now, use simple text overlap

        text1 = rule1.get("rule_text", "").lower()
        text2 = rule2.get("rule_text", "").lower()

        # Simple word overlap calculation
        words1 = set(text1.split())
        words2 = set(text2.split())

        if not words1 or not words2:
            return 0.0

        overlap = len(words1.intersection(words2))
        union = len(words1.union(words2))

        return overlap / union if union > 0 else 0.0

    async def _aggregate_with_llm(
        self,
        document_rules: Dict[str, List[Dict[str, Any]]],
        document_metadata: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Use LLM for sophisticated rule aggregation"""

        logger.info("Performing LLM-based rule aggregation")

        # Prepare context for aggregation
        context = await self._prepare_aggregation_context(document_metadata)

        # Use DSPy for aggregation
        _result = self.rule_aggregator(
            document_rules=str(document_rules)[:6000],  # Limit input size
            document_metadata=str(document_metadata)[:2000],
            aggregation_context=context
        )

        # TODO: Parse LLM output properly
        logger.warning("Using placeholder LLM aggregation result")

        return {
            "aggregated_rules": [],
            "potential_conflicts": [],
            "aggregation_notes": "Placeholder aggregation result"
        }

    async def _prepare_aggregation_context(
        self, document_metadata: List[Dict[str, Any]]
    ) -> str:
        """Prepare context for rule aggregation"""

        authorities = set(doc.get("authority", "") for doc in document_metadata)
        doc_types = set(doc.get("document_type", "") for doc in document_metadata)

        context = f"""
        Aggregating rules from multiple regulatory documents:
        - Authorities: {', '.join(authorities)}
        - Document types: {', '.join(doc_types)}
        - Vertical: {self.vertical}

        Aggregation strategy:
        1. Combine complementary rules that cover different aspects
        2. Identify overlapping rules and prefer more specific or recent versions
        3. Detect contradictions that require conflict resolution
        4. Maintain provenance information for audit trails
        """

        return context

    async def _post_process_aggregation(
        self,
        aggregation_result: Dict[str, Any],
        all_rules: List[Dict[str, Any]],
        initial_conflicts: List[Dict[str, Any]]
    ) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
        """Post-process aggregation results"""

        # For now, return all rules with enhanced conflict detection
        logger.info("Post-processing aggregation results")

        # Add unique identifiers and provenance
        processed_rules = []
        for i, rule in enumerate(all_rules):
            processed_rule = rule.copy()
            processed_rule["aggregated_rule_id"] = f"agg_rule_{i:04d}"
            processed_rule["aggregation_timestamp"] = "2024-01-01T00:00:00Z"
            processed_rules.append(processed_rule)

        # Enhanced conflict detection
        enhanced_conflicts = initial_conflicts.copy()

        # Add semantic conflict detection results
        # TODO: Implement advanced conflict detection

        logger.info(f"Post-processed {len(processed_rules)} rules with {len(enhanced_conflicts)} conflicts")

        return processed_rules, enhanced_conflicts

    async def _detect_conflicts_from_aggregated_rules(
        self,
        aggregated_rules: List[AggregatedRule],
        extracted_rules: List[Any]
    ) -> List[RuleConflict]:
        """
        Detect conflicts between aggregated rules.

        Args:
            aggregated_rules: List of AggregatedRule objects
            extracted_rules: Original ExtractedRule objects for detailed analysis

        Returns:
            List of RuleConflict objects
        """
        conflicts = []

        # Group rules by type
        rule_groups = {}
        for i, rule in enumerate(aggregated_rules):
            rule_type = rule.rule_type
            if rule_type not in rule_groups:
                rule_groups[rule_type] = []
            rule_groups[rule_type].append((i, rule))

        # Check for conflicts within each group
        for rule_type, group_rules in rule_groups.items():
            if len(group_rules) > 1:
                for i, (idx1, rule1) in enumerate(group_rules):
                    for idx2, rule2 in group_rules[i+1:]:
                        # Calculate similarity
                        similarity = await self._calculate_text_similarity(
                            rule1.rule_text, rule2.rule_text
                        )

                        # Check if rules are from different documents
                        if (similarity > 0.7 and
                            rule1.source_documents != rule2.source_documents):

                            # Determine conflict type
                            conflict_type = self._determine_conflict_type(rule1, rule2, similarity)
                            severity = self._determine_conflict_severity(rule1, rule2, similarity)

                            conflict = RuleConflict(
                                conflict_id=f"conflict_{len(conflicts):04d}",
                                conflicting_rule_ids=[rule1.aggregated_rule_id, rule2.aggregated_rule_id],
                                conflict_type=conflict_type,
                                severity=severity,
                                description=f"{conflict_type.capitalize()} between rules from different sources (similarity: {similarity:.2f})",
                                requires_manual_review=(severity == 'high')
                            )
                            conflicts.append(conflict)

        logger.info(f"Detected {len(conflicts)} conflicts from aggregated rules")
        return conflicts

    def _determine_conflict_type(self, rule1: AggregatedRule, rule2: AggregatedRule, similarity: float) -> str:
        """Determine the type of conflict between two rules"""
        if similarity > 0.9:
            return 'duplicate'
        elif similarity > 0.7:
            return 'overlap'
        else:
            return 'potential_contradiction'

    def _determine_conflict_severity(self, rule1: AggregatedRule, rule2: AggregatedRule, similarity: float) -> str:
        """Determine the severity of a conflict"""
        # High severity if both have high confidence and differ significantly
        if rule1.confidence > 0.8 and rule2.confidence > 0.8:
            if similarity < 0.85:
                return 'high'
            return 'medium'
        return 'low'

    async def _calculate_text_similarity(self, text1: str, text2: str) -> float:
        """Calculate similarity between two text strings"""
        # Simple word overlap calculation
        words1 = set(text1.lower().split())
        words2 = set(text2.lower().split())

        if not words1 or not words2:
            return 0.0

        overlap = len(words1.intersection(words2))
        union = len(words1.union(words2))

        return overlap / union if union > 0 else 0.0

    def _calculate_aggregation_confidence(self, aggregated_object: AggregatedRulesObject) -> float:
        """
        Calculate overall confidence for the aggregation.

        Considers:
        - Validation status
        - Number of rules aggregated
        - Average rule confidence
        - Conflict severity
        """
        if not aggregated_object.validate():
            return 0.4  # Low confidence if validation fails

        num_rules = len(aggregated_object.aggregated_rules)
        if num_rules == 0:
            return 0.5  # Medium-low confidence for empty aggregation

        # Get average rule confidence
        if num_rules > 0:
            avg_confidence = sum(r.confidence for r in aggregated_object.aggregated_rules) / num_rules
        else:
            avg_confidence = 0.5

        # Penalize for high-severity conflicts
        high_severity_conflicts = len(aggregated_object.get_conflicts_by_severity('high'))
        conflict_penalty = min(0.2, high_severity_conflicts * 0.05)

        # Weighted combination
        overall_confidence = (
            0.5 * avg_confidence +
            0.3 * (1.0 if num_rules > 0 else 0.5) +
            0.2 * (1.0 - conflict_penalty)
        )

        return min(overall_confidence, 1.0)
