"""
Conflict Resolution Agent for regulog

Resolves conflicts between rules from different regulatory documents.
Uses compositional verification by querying upstream AggregatedRulesObject.
Returns ResolvedRulesObject for downstream processing.
"""

import logging
from typing import Dict, List, Any
import time

from ._dspy_compat import dspy
from .base import AgentResult, BaseRegulogAgent
from ..objects import AggregatedRulesObject, ResolvedRulesObject, ResolvedRule, ConflictResolution as ResolvedConflict

try:
    import structlog
    logger = structlog.get_logger(__name__)
except ImportError:
    logger = logging.getLogger(__name__)


class ConflictResolution(dspy.Signature):
    """Resolve conflicts between regulatory rules from different documents"""

    conflicting_rules = dspy.InputField(desc="Rules that are in conflict")
    conflict_details = dspy.InputField(desc="Details about the nature of conflicts")
    resolution_context = dspy.InputField(desc="Context for conflict resolution strategy")
    document_hierarchy = dspy.InputField(desc="Hierarchy and precedence information")

    resolved_rules = dspy.OutputField(desc="Final resolved rules after conflict resolution")
    resolution_rationale = dspy.OutputField(desc="Explanation of resolution decisions")
    confidence_assessment = dspy.OutputField(desc="Confidence in resolution quality")


class ConflictResolverAgent(BaseRegulogAgent):
    """
    Agent for resolving conflicts between rules from different documents

    Implements various conflict resolution strategies:
    - Hierarchical priority (primary regulation > guidance)
    - Temporal priority (newer rules > older rules)
    - Specificity priority (specific > general)
    - Jurisdictional priority (local > international)
    - Expert interpretation for complex cases
    """

    def __init__(self, agent_name: str, vertical: str = "financial_services"):
        super().__init__(agent_name, vertical)
        self.conflict_resolver = dspy.ChainOfThought(ConflictResolution)

        # Define resolution strategy priority
        self.resolution_strategies = [
            "hierarchical_priority",
            "temporal_priority",
            "specificity_priority",
            "jurisdictional_priority",
            "expert_interpretation"
        ]

    async def process(self, input_data: Any, **kwargs) -> 'AgentResult':
        """
        Process input data and return ResolvedRulesObject.

        Args:
            input_data: AggregatedRulesObject or dict with aggregated rules

        Returns:
            AgentResult containing ResolvedRulesObject with compositional verification
        """
        from .base import AgentResult

        start_time = time.time()

        # Handle different input types
        if isinstance(input_data, AggregatedRulesObject):
            # Direct AggregatedRulesObject - compositional processing
            resolved_object = await self.resolve_from_aggregated_object(input_data)
        elif isinstance(input_data, dict) and "aggregated_object" in input_data:
            # Dictionary with aggregated object
            aggregated_obj = input_data["aggregated_object"]
            resolved_object = await self.resolve_from_aggregated_object(aggregated_obj)
        elif isinstance(input_data, dict) and "conflicts" in input_data:
            # Legacy dict format
            logger.warning("Received legacy dict format, converting to objects")
            resolved_object = await self.resolve_conflicts(
                input_data.get("rules", []),
                input_data["conflicts"],
                input_data.get("document_metadata", [])
            )
        else:
            # Empty resolution
            resolved_object = ResolvedRulesObject(
                resolved_rules=[],
                conflict_resolutions=[],
                upstream_object=None,
                metadata={"input": str(input_data)},
                agent_name=self.agent_name
            )

        # Calculate confidence
        confidence = self._calculate_resolution_confidence(resolved_object)

        result_data = {
            'resolved_object': resolved_object,
            'rules_count': len(resolved_object.resolved_rules),
            'conflicts_resolved': len(resolved_object.resolutions),
            'validation_passed': resolved_object.validate(),
            'needs_review': len(resolved_object.get_rules_needing_review())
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

    async def resolve_from_aggregated_object(
        self,
        aggregated_object: AggregatedRulesObject
    ) -> ResolvedRulesObject:
        """
        Resolve conflicts from AggregatedRulesObject.

        This implements compositional verification by querying the upstream object.

        Args:
            aggregated_object: AggregatedRulesObject from RuleAggregatorAgent

        Returns:
            ResolvedRulesObject with resolved rules and conflict resolutions
        """
        logger.info("Resolving conflicts from AggregatedRulesObject")

        # Check upstream object validation (compositional verification)
        state = aggregated_object.get_verification_state()
        if not state['verification_context']['is_valid']:
            logger.warning("Upstream aggregated object failed validation")

        # Query for high-severity conflicts that need resolution
        high_severity_conflicts = aggregated_object.get_conflicts_by_severity('high')
        medium_severity_conflicts = aggregated_object.get_conflicts_by_severity('medium')

        conflicts_to_resolve = high_severity_conflicts + medium_severity_conflicts

        logger.info(f"Resolving {len(conflicts_to_resolve)} conflicts")

        # If no conflicts, all rules are resolved
        if not conflicts_to_resolve:
            resolved_rules = [
                ResolvedRule(
                    resolved_rule_id=f"resolved_{agg_rule.aggregated_rule_id}",
                    source_aggregated_id=agg_rule.aggregated_rule_id,
                    rule_text=agg_rule.rule_text,
                    rule_type=agg_rule.rule_type,
                    confidence=agg_rule.confidence,
                    resolution_applied=False,
                    resolution_strategy=None,
                    resolution_rationale=None
                )
                for agg_rule in aggregated_object.aggregated_rules
            ]

            return ResolvedRulesObject(
                resolved_rules=resolved_rules,
                conflict_resolutions=[],
                upstream_object=aggregated_object,
                metadata={
                    'total_rules': len(resolved_rules),
                    'conflicts_resolved': 0,
                    'no_conflicts_detected': True
                },
                agent_name=self.agent_name
            )

        # Build document hierarchy from upstream metadata
        doc_metadata = aggregated_object.metadata.get('source_documents', [])
        doc_hierarchy = await self._build_document_hierarchy_from_names(doc_metadata)

        # Resolve each conflict
        all_resolutions = []
        rules_to_keep = set()
        rules_to_discard = set()

        for conflict in conflicts_to_resolve:
            # Get the rules involved in this conflict
            conflicting_rule_ids = conflict.conflicting_rule_ids
            conflicting_rules = [
                rule for rule in aggregated_object.aggregated_rules
                if rule.aggregated_rule_id in conflicting_rule_ids
            ]

            # Resolve the conflict
            resolution = await self._resolve_conflict_compositional(
                conflict, conflicting_rules, doc_hierarchy
            )

            all_resolutions.append(resolution)

            # Track which rules to keep/discard
            if resolution.chosen_rule_id:
                rules_to_keep.add(resolution.chosen_rule_id)
            rules_to_discard.update(resolution.discarded_rule_ids)

        # Create resolved rules
        resolved_rules = []
        for agg_rule in aggregated_object.aggregated_rules:
            rule_id = agg_rule.aggregated_rule_id

            if rule_id in rules_to_discard:
                # Skip discarded rules
                continue

            # Check if this rule had a resolution applied
            resolution_applied = rule_id in rules_to_keep
            resolution_info = None

            if resolution_applied:
                # Find the resolution for this rule
                for res in all_resolutions:
                    if res.chosen_rule_id == rule_id:
                        resolution_info = {
                            'strategy': res.resolution_strategy,
                            'rationale': res.resolution_rationale
                        }
                        break

            resolved_rule = ResolvedRule(
                resolved_rule_id=f"resolved_{rule_id}",
                source_aggregated_id=rule_id,
                rule_text=agg_rule.rule_text,
                rule_type=agg_rule.rule_type,
                confidence=agg_rule.confidence,
                resolution_applied=resolution_applied,
                resolution_strategy=resolution_info['strategy'] if resolution_info else None,
                resolution_rationale=resolution_info['rationale'] if resolution_info else None
            )
            resolved_rules.append(resolved_rule)

        # Build metadata
        metadata = {
            'total_input_rules': len(aggregated_object.aggregated_rules),
            'resolved_rules_count': len(resolved_rules),
            'conflicts_resolved': len(all_resolutions),
            'rules_discarded': len(rules_to_discard),
            'resolution_strategies_used': list(set(res.resolution_strategy for res in all_resolutions))
        }

        # Create ResolvedRulesObject
        return ResolvedRulesObject(
            resolved_rules=resolved_rules,
            conflict_resolutions=all_resolutions,
            upstream_object=aggregated_object,
            metadata=metadata,
            agent_name=self.agent_name
        )

    async def resolve_conflicts(
        self,
        rules: List[Dict[str, Any]],
        conflicts: List[Dict[str, Any]],
        document_metadata: List[Dict[str, Any]]
    ) -> ResolvedRulesObject:
        """
        Resolve conflicts between rules from multiple documents

        Args:
            rules: List of aggregated rules
            conflicts: List of detected conflicts
            document_metadata: Metadata for source documents

        Returns:
            Dictionary containing resolved rules and resolution information
        """
        logger.info(f"Resolving {len(conflicts)} conflicts")

        if not conflicts:
            return {
                "resolved_rules": rules,
                "conflict_resolutions": [],
                "resolution_metadata": {
                    "conflicts_resolved": 0,
                    "resolution_time_ms": 0
                }
            }

        try:
            # Group conflicts by type
            conflict_groups = await self._group_conflicts_by_type(conflicts)

            # Build document hierarchy for precedence resolution
            doc_hierarchy = await self._build_document_hierarchy(document_metadata)

            # Resolve each conflict group
            all_resolutions = []
            resolved_rules = rules.copy()

            for conflict_type, conflict_group in conflict_groups.items():
                logger.info(f"Resolving {len(conflict_group)} {conflict_type} conflicts")

                group_resolutions = await self._resolve_conflict_group(
                    conflict_group, resolved_rules, doc_hierarchy
                )

                all_resolutions.extend(group_resolutions)

                # Apply resolutions to rule set
                resolved_rules = await self._apply_resolutions(
                    resolved_rules, group_resolutions
                )

            return {
                "resolved_rules": resolved_rules,
                "conflict_resolutions": all_resolutions,
                "resolution_metadata": {
                    "conflicts_resolved": len(all_resolutions),
                    "resolution_strategies_used": list(set(
                        res.get("resolution_method") for res in all_resolutions
                    ))
                }
            }

        except Exception as e:
            logger.error(f"Conflict resolution failed: {e}", exc_info=True)
            return {
                "resolved_rules": rules,
                "conflict_resolutions": [],
                "resolution_metadata": {"error": str(e)}
            }

    async def _group_conflicts_by_type(
        self, conflicts: List[Dict[str, Any]]
    ) -> Dict[str, List[Dict[str, Any]]]:
        """Group conflicts by their type for targeted resolution"""

        conflict_groups = {}

        for conflict in conflicts:
            conflict_type = conflict.get("conflict_type", "unknown")
            if conflict_type not in conflict_groups:
                conflict_groups[conflict_type] = []
            conflict_groups[conflict_type].append(conflict)

        return conflict_groups

    async def _build_document_hierarchy(
        self, document_metadata: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Build document hierarchy for precedence-based resolution"""

        hierarchy = {
            "primary_regulations": [],
            "guidance_documents": [],
            "policy_statements": [],
            "case_law": [],
            "technical_standards": []
        }

        for doc in document_metadata:
            doc_type = doc.get("document_type", "").lower()
            doc_id = doc.get("document_id")

            if "primary" in doc_type or "regulation" in doc_type:
                hierarchy["primary_regulations"].append(doc_id)
            elif "guidance" in doc_type:
                hierarchy["guidance_documents"].append(doc_id)
            elif "policy" in doc_type:
                hierarchy["policy_statements"].append(doc_id)
            elif "case" in doc_type or "law" in doc_type:
                hierarchy["case_law"].append(doc_id)
            elif "technical" in doc_type or "standard" in doc_type:
                hierarchy["technical_standards"].append(doc_id)

        return hierarchy

    async def _resolve_conflict_group(
        self,
        conflicts: List[Dict[str, Any]],
        rules: List[Dict[str, Any]],
        doc_hierarchy: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Resolve a group of similar conflicts"""

        resolutions = []

        for conflict in conflicts:
            resolution = await self._resolve_single_conflict(
                conflict, rules, doc_hierarchy
            )
            resolutions.append(resolution)

        return resolutions

    async def _resolve_single_conflict(
        self,
        conflict: Dict[str, Any],
        rules: List[Dict[str, Any]],
        doc_hierarchy: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Resolve a single conflict using appropriate strategy"""

        conflict_id = conflict.get("conflict_id")
        rule_ids = conflict.get("rule_ids", [])

        # Get conflicting rules
        conflicting_rules = [
            rule for rule in rules
            if rule.get("rule_id") in rule_ids
        ]

        logger.info(f"Resolving conflict {conflict_id} with {len(conflicting_rules)} rules")

        # Try each resolution strategy in order
        for strategy in self.resolution_strategies:
            resolution_result = await self._apply_resolution_strategy(
                strategy, conflicting_rules, conflict, doc_hierarchy
            )

            if resolution_result.get("success", False):
                return {
                    "conflict_id": conflict_id,
                    "resolution_method": strategy,
                    "resolved_rule_id": resolution_result.get("chosen_rule_id"),
                    "discarded_rule_ids": resolution_result.get("discarded_rule_ids", []),
                    "resolution_rationale": resolution_result.get("rationale"),
                    "confidence_score": resolution_result.get("confidence", 0.5),
                    "resolution_timestamp": "2024-01-01T00:00:00Z"
                }

        # If no strategy succeeded, use expert interpretation (LLM)
        logger.warning(f"No automatic resolution for conflict {conflict_id}, using LLM")

        llm_resolution = await self._resolve_with_llm(
            conflicting_rules, conflict, doc_hierarchy
        )

        return {
            "conflict_id": conflict_id,
            "resolution_method": "expert_interpretation",
            "resolved_rule_id": llm_resolution.get("chosen_rule_id"),
            "discarded_rule_ids": llm_resolution.get("discarded_rule_ids", []),
            "resolution_rationale": llm_resolution.get("rationale"),
            "confidence_score": llm_resolution.get("confidence", 0.3),
            "resolution_timestamp": "2024-01-01T00:00:00Z"
        }

    async def _apply_resolution_strategy(
        self,
        strategy: str,
        conflicting_rules: List[Dict[str, Any]],
        conflict: Dict[str, Any],
        doc_hierarchy: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Apply a specific resolution strategy"""

        if strategy == "hierarchical_priority":
            return await self._resolve_by_hierarchy(conflicting_rules, doc_hierarchy)
        elif strategy == "temporal_priority":
            return await self._resolve_by_temporal_priority(conflicting_rules)
        elif strategy == "specificity_priority":
            return await self._resolve_by_specificity(conflicting_rules)
        elif strategy == "jurisdictional_priority":
            return await self._resolve_by_jurisdiction(conflicting_rules)
        else:
            return {"success": False, "reason": f"Unknown strategy: {strategy}"}

    async def _resolve_by_hierarchy(
        self,
        conflicting_rules: List[Dict[str, Any]],
        doc_hierarchy: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Resolve conflict using document hierarchy"""

        # Priority order: primary_regulations > guidance_documents > policy_statements > case_law > technical_standards
        hierarchy_order = [
            "primary_regulations",
            "guidance_documents",
            "policy_statements",
            "case_law",
            "technical_standards"
        ]

        for hierarchy_level in hierarchy_order:
            docs_at_level = doc_hierarchy.get(hierarchy_level, [])

            for rule in conflicting_rules:
                if rule.get("source_document") in docs_at_level:
                    other_rules = [r for r in conflicting_rules if r != rule]
                    return {
                        "success": True,
                        "chosen_rule_id": rule.get("rule_id"),
                        "discarded_rule_ids": [r.get("rule_id") for r in other_rules],
                        "rationale": f"Selected rule from {hierarchy_level} based on document hierarchy",
                        "confidence": 0.9
                    }

        return {"success": False, "reason": "No hierarchical precedence found"}

    async def _resolve_by_temporal_priority(
        self, conflicting_rules: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Resolve conflict by choosing the most recent rule"""

        # TODO: Implement proper date parsing and comparison
        # For now, use placeholder logic

        # Sort by version (assuming higher version = newer)
        rules_with_versions = [
            (rule, rule.get("version", "0.0"))
            for rule in conflicting_rules
        ]

        sorted_rules = sorted(rules_with_versions, key=lambda x: x[1], reverse=True)

        if len(sorted_rules) > 0:
            chosen_rule = sorted_rules[0][0]
            other_rules = [r[0] for r in sorted_rules[1:]]

            return {
                "success": True,
                "chosen_rule_id": chosen_rule.get("rule_id"),
                "discarded_rule_ids": [r.get("rule_id") for r in other_rules],
                "rationale": f"Selected most recent rule (version {chosen_rule.get('version')})",
                "confidence": 0.8
            }

        return {"success": False, "reason": "Could not determine temporal precedence"}

    async def _resolve_by_specificity(
        self, conflicting_rules: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Resolve conflict by choosing the most specific rule"""

        # Measure specificity by rule text length and number of conditions
        specificity_scores = []

        for rule in conflicting_rules:
            text_length = len(rule.get("rule_text", ""))
            conditions_count = len(rule.get("conditions", []))
            entities_count = len(rule.get("entities", []))

            # Simple specificity score
            specificity = text_length + (conditions_count * 50) + (entities_count * 25)
            specificity_scores.append((rule, specificity))

        # Choose rule with highest specificity
        if specificity_scores:
            sorted_by_specificity = sorted(specificity_scores, key=lambda x: x[1], reverse=True)
            chosen_rule = sorted_by_specificity[0][0]
            other_rules = [r[0] for r in sorted_by_specificity[1:]]

            return {
                "success": True,
                "chosen_rule_id": chosen_rule.get("rule_id"),
                "discarded_rule_ids": [r.get("rule_id") for r in other_rules],
                "rationale": f"Selected most specific rule (specificity score: {sorted_by_specificity[0][1]})",
                "confidence": 0.7
            }

        return {"success": False, "reason": "Could not determine specificity precedence"}

    async def _resolve_by_jurisdiction(
        self, conflicting_rules: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Resolve conflict by jurisdictional priority"""

        # Simple jurisdiction priority: local > national > international
        jurisdiction_priority = {
            "local": 3,
            "national": 2,
            "uk": 2,  # Treat UK as national level
            "eu": 1,
            "international": 1
        }

        rules_with_priority = []
        for rule in conflicting_rules:
            jurisdiction = rule.get("jurisdiction", "").lower()
            priority = jurisdiction_priority.get(jurisdiction, 0)
            rules_with_priority.append((rule, priority))

        # Choose rule with highest jurisdictional priority
        if rules_with_priority:
            sorted_by_jurisdiction = sorted(rules_with_priority, key=lambda x: x[1], reverse=True)

            # Only use if there's a clear winner
            if sorted_by_jurisdiction[0][1] > sorted_by_jurisdiction[1][1]:
                chosen_rule = sorted_by_jurisdiction[0][0]
                other_rules = [r[0] for r in sorted_by_jurisdiction[1:]]

                return {
                    "success": True,
                    "chosen_rule_id": chosen_rule.get("rule_id"),
                    "discarded_rule_ids": [r.get("rule_id") for r in other_rules],
                    "rationale": f"Selected rule from higher priority jurisdiction ({chosen_rule.get('jurisdiction')})",
                    "confidence": 0.8
                }

        return {"success": False, "reason": "No clear jurisdictional precedence"}

    async def _resolve_with_llm(
        self,
        conflicting_rules: List[Dict[str, Any]],
        conflict: Dict[str, Any],
        doc_hierarchy: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Use LLM for expert interpretation of complex conflicts.

        Imports ``regulog_llm`` lazily; if it is not installed, falls back to a
        deterministic placeholder (chooses first rule). Install ``regulog-llm``
        to enable proper LLM-driven rationalization.
        """

        logger.info("Using LLM for conflict resolution")

        try:  # lazy optional dep
            import regulog_llm  # noqa: F401  type: ignore
            _llm_available = True
        except Exception:
            _llm_available = False

        if not _llm_available:
            logger.info(
                "regulog_llm not installed; using deterministic placeholder resolution. "
                "Install regulog-llm for LLM-driven conflict rationalization."
            )

        # TODO: when regulog_llm is available, route through its provider abstraction
        # For now, return first rule as placeholder
        if conflicting_rules:
            chosen_rule = conflicting_rules[0]
            other_rules = conflicting_rules[1:]

            return {
                "chosen_rule_id": chosen_rule.get("rule_id"),
                "discarded_rule_ids": [r.get("rule_id") for r in other_rules],
                "rationale": "Placeholder LLM resolution - chose first rule",
                "confidence": 0.5
            }

        return {
            "chosen_rule_id": None,
            "discarded_rule_ids": [],
            "rationale": "No rules to resolve",
            "confidence": 0.0
        }

    async def _apply_resolutions(
        self,
        rules: List[Dict[str, Any]],
        resolutions: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """Apply conflict resolutions to the rule set"""

        # Collect all discarded rule IDs
        discarded_ids = set()
        for resolution in resolutions:
            discarded_ids.update(resolution.get("discarded_rule_ids", []))

        # Filter out discarded rules
        resolved_rules = [
            rule for rule in rules
            if rule.get("rule_id") not in discarded_ids
        ]

        # Add resolution metadata to chosen rules
        for resolution in resolutions:
            chosen_id = resolution.get("resolved_rule_id")
            for rule in resolved_rules:
                if rule.get("rule_id") == chosen_id:
                    rule["conflict_resolution"] = {
                        "conflict_id": resolution.get("conflict_id"),
                        "resolution_method": resolution.get("resolution_method"),
                        "rationale": resolution.get("resolution_rationale"),
                        "confidence": resolution.get("confidence_score")
                    }

        logger.info(f"Applied {len(resolutions)} resolutions, {len(resolved_rules)} rules remaining")

        return resolved_rules

    async def _resolve_conflict_compositional(
        self,
        conflict: Any,  # RuleConflict object
        conflicting_rules: List[Any],  # AggregatedRule objects
        doc_hierarchy: Dict[str, Any]
    ) -> ResolvedConflict:
        """
        Resolve a conflict using compositional data from upstream objects.

        Args:
            conflict: RuleConflict from aggregated object
            conflicting_rules: List of AggregatedRule objects in conflict
            doc_hierarchy: Document hierarchy for precedence

        Returns:
            ResolvedConflict object
        """
        logger.info(f"Resolving conflict {conflict.conflict_id}")

        # Try each resolution strategy
        for strategy in self.resolution_strategies:
            result = await self._apply_resolution_strategy_compositional(
                strategy, conflicting_rules, conflict, doc_hierarchy
            )

            if result.get("success", False):
                return ResolvedConflict(
                    conflict_id=conflict.conflict_id,
                    chosen_rule_id=result.get("chosen_rule_id"),
                    discarded_rule_ids=result.get("discarded_rule_ids", []),
                    resolution_strategy=strategy,
                    resolution_rationale=result.get("rationale"),
                    confidence_score=result.get("confidence", 0.5),
                    requires_manual_review=False
                )

        # If no strategy succeeded, mark for manual review
        logger.warning(f"No automatic resolution for conflict {conflict.conflict_id}")

        return ResolvedConflict(
            conflict_id=conflict.conflict_id,
            chosen_rule_id=conflicting_rules[0].aggregated_rule_id if conflicting_rules else None,
            discarded_rule_ids=[r.aggregated_rule_id for r in conflicting_rules[1:]] if len(conflicting_rules) > 1 else [],
            resolution_strategy="manual_review_required",
            resolution_rationale="No automatic resolution strategy succeeded",
            confidence_score=0.3,
            requires_manual_review=True
        )

    async def _apply_resolution_strategy_compositional(
        self,
        strategy: str,
        conflicting_rules: List[Any],  # AggregatedRule objects
        conflict: Any,
        doc_hierarchy: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Apply resolution strategy to AggregatedRule objects"""

        if strategy == "hierarchical_priority":
            return await self._resolve_by_hierarchy_compositional(conflicting_rules, doc_hierarchy)
        elif strategy == "temporal_priority":
            return await self._resolve_by_temporal_priority_compositional(conflicting_rules)
        elif strategy == "specificity_priority":
            return await self._resolve_by_specificity_compositional(conflicting_rules)
        elif strategy == "jurisdictional_priority":
            return await self._resolve_by_jurisdiction_compositional(conflicting_rules)
        else:
            return {"success": False, "reason": f"Unknown strategy: {strategy}"}

    async def _resolve_by_hierarchy_compositional(
        self,
        conflicting_rules: List[Any],
        doc_hierarchy: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Resolve using document hierarchy with AggregatedRule objects"""

        hierarchy_order = [
            "primary_regulations",
            "guidance_documents",
            "policy_statements",
            "case_law",
            "technical_standards"
        ]

        for hierarchy_level in hierarchy_order:
            docs_at_level = doc_hierarchy.get(hierarchy_level, [])

            for rule in conflicting_rules:
                # Check if any source document is in this hierarchy level
                for source_doc in rule.source_documents:
                    if source_doc in docs_at_level:
                        other_rules = [r for r in conflicting_rules if r != rule]
                        return {
                            "success": True,
                            "chosen_rule_id": rule.aggregated_rule_id,
                            "discarded_rule_ids": [r.aggregated_rule_id for r in other_rules],
                            "rationale": f"Selected rule from {hierarchy_level} based on document hierarchy",
                            "confidence": 0.9
                        }

        return {"success": False, "reason": "No hierarchical precedence found"}

    async def _resolve_by_temporal_priority_compositional(
        self,
        conflicting_rules: List[Any]
    ) -> Dict[str, Any]:
        """Resolve by temporal priority with AggregatedRule objects"""
        # For now, prefer non-merged rules over merged ones
        non_merged = [r for r in conflicting_rules if not r.is_merged]

        if len(non_merged) == 1:
            chosen = non_merged[0]
            others = [r for r in conflicting_rules if r != chosen]
            return {
                "success": True,
                "chosen_rule_id": chosen.aggregated_rule_id,
                "discarded_rule_ids": [r.aggregated_rule_id for r in others],
                "rationale": "Selected non-merged rule as more recent",
                "confidence": 0.7
            }

        return {"success": False, "reason": "Could not determine temporal precedence"}

    async def _resolve_by_specificity_compositional(
        self,
        conflicting_rules: List[Any]
    ) -> Dict[str, Any]:
        """Resolve by specificity with AggregatedRule objects"""

        specificity_scores = []
        for rule in conflicting_rules:
            text_length = len(rule.rule_text)
            # Simple specificity score
            specificity = text_length
            specificity_scores.append((rule, specificity))

        if specificity_scores:
            sorted_by_specificity = sorted(specificity_scores, key=lambda x: x[1], reverse=True)
            chosen = sorted_by_specificity[0][0]
            others = [r[0] for r in sorted_by_specificity[1:]]

            return {
                "success": True,
                "chosen_rule_id": chosen.aggregated_rule_id,
                "discarded_rule_ids": [r.aggregated_rule_id for r in others],
                "rationale": f"Selected most specific rule (specificity score: {sorted_by_specificity[0][1]})",
                "confidence": 0.7
            }

        return {"success": False, "reason": "Could not determine specificity"}

    async def _resolve_by_jurisdiction_compositional(
        self,
        conflicting_rules: List[Any]
    ) -> Dict[str, Any]:
        """Resolve by jurisdictional priority with AggregatedRule objects"""
        # Simplified jurisdiction logic
        # For now, just return failure - would need jurisdiction info in rules
        return {"success": False, "reason": "Jurisdiction information not available"}

    async def _build_document_hierarchy_from_names(
        self,
        doc_names: List[str]
    ) -> Dict[str, Any]:
        """Build document hierarchy from document names"""

        hierarchy = {
            "primary_regulations": [],
            "guidance_documents": [],
            "policy_statements": [],
            "case_law": [],
            "technical_standards": []
        }

        for doc_name in doc_names:
            doc_lower = str(doc_name).lower()

            if any(term in doc_lower for term in ['regulation', 'primary', 'act', 'rule']):
                hierarchy["primary_regulations"].append(doc_name)
            elif 'guidance' in doc_lower:
                hierarchy["guidance_documents"].append(doc_name)
            elif 'policy' in doc_lower:
                hierarchy["policy_statements"].append(doc_name)
            elif any(term in doc_lower for term in ['case', 'law', 'court']):
                hierarchy["case_law"].append(doc_name)
            elif any(term in doc_lower for term in ['technical', 'standard', 'spec']):
                hierarchy["technical_standards"].append(doc_name)
            else:
                # Default to guidance
                hierarchy["guidance_documents"].append(doc_name)

        return hierarchy

    def _calculate_resolution_confidence(self, resolved_object: ResolvedRulesObject) -> float:
        """
        Calculate overall confidence for the resolution.

        Considers:
        - Validation status
        - Number of conflicts resolved
        - Resolution strategies used
        - Rules needing manual review
        """
        if not resolved_object.validate():
            return 0.4  # Low confidence if validation fails

        num_resolutions = len(resolved_object.resolutions)
        if num_resolutions == 0:
            # No conflicts to resolve is good
            return 0.95

        # Calculate average resolution confidence
        if num_resolutions > 0:
            avg_resolution_conf = sum(
                res.confidence_score for res in resolved_object.resolutions
            ) / num_resolutions
        else:
            avg_resolution_conf = 0.5

        # Penalize for manual reviews needed
        manual_reviews = len(resolved_object.get_rules_needing_review())
        review_penalty = min(0.3, manual_reviews * 0.05)

        # Weighted combination
        overall_confidence = (
            0.6 * avg_resolution_conf +
            0.4 * (1.0 - review_penalty)
        )

        return min(overall_confidence, 1.0)
