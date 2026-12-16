"""Compliance engine — orchestrates regulog's runtime verification flow.

The :class:`ComplianceEngine` ties together:

1. Semantic search (a `regulog-search` instance) for relevant regulations.
2. LLM generation (an :class:`regulog_runtime.proof_generator.LLMProofGenerator`
   from the ``regulog-llm`` distribution) of dual-engine compliance proofs.
3. Dual-engine execution via a
   :class:`regulog_runtime.interfaces.DatalogEngine` and a
   :class:`regulog_runtime.interfaces.AuditTrailEngine`.
4. Optional multi-agent policy negotiation (lazy-imported; an absent
   negotiation module is treated as "no policies to negotiate").

This is the primary runtime entry point.
"""

from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Dict, List, Optional

from regulog_runtime.artifacts import (
    ArenaMetrics,
    ProtocolConstraint,
    VerificationArtifact,
)
from regulog_runtime.generated_code import GeneratedComplianceProof
from regulog_runtime.interfaces import AuditTrailEngine, DatalogEngine
from regulog_runtime.proof_extra import CombinedProof
from regulog_runtime.proof_generator import LLMProofGenerator, ProofGenerationContext


def _load_negotiation():
    """Lazy-import the negotiation module.

    Returns ``(AgentPolicy, NegotiationEngine, PolicyCaptureEngine)`` if the
    legacy ``regulog.negotiation`` package is importable, otherwise ``None``.
    Lazy because not every runtime caller has the negotiation surface
    available, and we want the rest of the engine to keep working when it
    isn't.
    """
    try:
        from regulog.negotiation import (
            AgentPolicy,
            NegotiationEngine,
            PolicyCaptureEngine,
        )
        return AgentPolicy, NegotiationEngine, PolicyCaptureEngine
    except ImportError:
        return None


@dataclass
class ComplianceVerificationRequest:
    """Request for compliance verification."""

    user_message: str
    client_profile: Dict[str, Any]
    scenario: Dict[str, Any]
    additional_context: Optional[Dict[str, Any]] = None
    negotiation_policies: Optional[List[Dict[str, Any]]] = None
    negotiation_requirements_by_agent: Optional[Dict[str, str]] = None


@dataclass
class ComplianceVerificationResult:
    """Complete compliance verification result."""

    request_id: str
    compliant: bool
    combined_proof: CombinedProof
    generated_code: GeneratedComplianceProof
    regulations_considered: List[Dict[str, Any]]
    response_message: str
    verification_time_ms: int
    negotiation_result: Optional[Dict[str, Any]] = None
    verification_artifact: Optional[Dict[str, Any]] = None
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())

    def to_client_response(self) -> Dict[str, Any]:
        """Format for client-facing response."""
        return {
            "message": self.response_message,
            "compliant": self.compliant,
            "audit_trail_id": self.request_id,
            "timestamp": self.timestamp,
            "mathematical_proof_available": True,
            "regulations_considered": len(self.regulations_considered),
            "negotiation_success": (
                self.negotiation_result.get("success")
                if self.negotiation_result is not None
                else None
            ),
            "arena_security_score": (
                self.verification_artifact.get("arena_metrics", {}).get("security_score")
                if self.verification_artifact is not None
                else None
            ),
        }

    def to_audit_trail(self) -> Dict[str, Any]:
        """Complete audit trail for regulators."""
        return {
            "audit_trail_id": self.request_id,
            "timestamp": self.timestamp,
            "verification_time_ms": self.verification_time_ms,
            "client_profile": "REDACTED_FOR_PRIVACY",
            "regulations_considered": self.regulations_considered,
            "generated_code": {
                "datalog_rules": self.generated_code.datalog_code.rules,
                "squirrel_code": self.generated_code.squirrel_code.code,
                "llm_model": self.generated_code.llm_model,
                "generation_timestamp": self.generated_code.generation_timestamp,
            },
            "compliance_proof": self.combined_proof.to_audit_format(),
            "negotiation": self.negotiation_result,
            "verification_artifact": self.verification_artifact,
            "final_decision": {
                "compliant": self.compliant,
                "engines_consistent": self.combined_proof.is_consistent(),
            },
        }

    def get_summary(self) -> str:
        """Human-readable summary."""
        return (
            f"Verification {self.request_id}\n"
            f"Compliance: {'COMPLIANT' if self.compliant else 'NON-COMPLIANT'}\n"
            f"Regulations Considered: {len(self.regulations_considered)}\n"
            f"Verification Time: {self.verification_time_ms}ms\n"
            f"Engines Consistent: {self.combined_proof.is_consistent()}\n"
            f"Datalog Result: {self.combined_proof.datalog_proof.result}\n"
            f"Violations Found: {len(self.combined_proof.execution_trace.violations)}"
        )


class ComplianceEngine:
    """Main regulog compliance verification engine.

    Orchestrates the complete flow: semantic search, LLM generation,
    dual-engine execution, optional negotiation, response formatting, and
    artifact assembly. Dependency-injected to keep the orchestration
    decoupled from concrete reasoners.
    """

    def __init__(
        self,
        semantic_search,  # regulog_search.TwoLevelSemanticSearch (lazy)
        datalog_engine: DatalogEngine,
        audit_engine: AuditTrailEngine,
        llm_generator: LLMProofGenerator,
    ):
        self.search = semantic_search
        self.datalog_engine = datalog_engine
        self.audit_engine = audit_engine
        self.llm_generator = llm_generator

        negotiation = _load_negotiation()
        if negotiation is None:
            self._agent_policy_cls = None
            self.negotiation_engine = None
            self.policy_capture_engine = None
        else:
            agent_policy_cls, negotiation_engine_cls, policy_capture_engine_cls = negotiation
            self._agent_policy_cls = agent_policy_cls
            self.negotiation_engine = negotiation_engine_cls()
            self.policy_capture_engine = policy_capture_engine_cls()

    async def verify_compliance(
        self,
        request: ComplianceVerificationRequest,
    ) -> ComplianceVerificationResult:
        """Run the complete dual-engine verification flow."""
        start_time = time.time()
        request_id = self._generate_request_id()

        negotiation_result = self._negotiate_policies(request)
        collective_policy = None
        if negotiation_result and negotiation_result.get("success"):
            collective_policy = negotiation_result.get("collective_policy")

        regulations = await self._search_regulations(request)

        merged_context = dict(request.additional_context or {})
        if negotiation_result is not None:
            merged_context["negotiation"] = negotiation_result

        generation_context = ProofGenerationContext(
            scenario=request.scenario,
            regulations=regulations,
            client_profile=request.client_profile,
            additional_context=merged_context,
        )

        generated_proof = await self.llm_generator.generate_proof(generation_context)

        if not generated_proof.validate():
            raise ValueError(
                "LLM-generated code failed validation. "
                "Datalog and Squirrel code may have syntax errors."
            )

        facts = self._client_profile_to_facts(
            request.client_profile,
            request.scenario,
            collective_policy=collective_policy,
        )
        args = self._scenario_to_args(request.scenario, request.client_profile)

        combined_proof = await generated_proof.execute_with_engines(
            datalog_engine=self.datalog_engine,
            audit_engine=self.audit_engine,
            facts=facts,
            squirrel_args=args,
        )

        compliant = combined_proof.get_compliance_status()
        if negotiation_result and not negotiation_result.get("success", False):
            compliant = False

        response_message = self._generate_response_message(
            compliant=compliant,
            violations=combined_proof.execution_trace.violations,
            scenario=request.scenario,
            client_profile=request.client_profile,
            negotiation_result=negotiation_result,
        )

        verification_time = int((time.time() - start_time) * 1000)
        artifact = self._build_verification_artifact(
            request_id=request_id,
            compliant=compliant,
            scenario=request.scenario,
            combined_proof=combined_proof,
            negotiation_result=negotiation_result,
            verification_time_ms=verification_time,
        )

        return ComplianceVerificationResult(
            request_id=request_id,
            compliant=compliant,
            combined_proof=combined_proof,
            generated_code=generated_proof,
            regulations_considered=regulations,
            response_message=response_message,
            verification_time_ms=verification_time,
            negotiation_result=negotiation_result,
            verification_artifact=artifact.to_dict(),
        )

    async def _search_regulations(
        self,
        request: ComplianceVerificationRequest,
    ) -> List[Dict[str, Any]]:
        """Search for relevant regulations via the injected semantic-search instance."""
        product = request.scenario.get("product", "")
        amount = request.scenario.get("amount", "")
        client_type = request.client_profile.get("client_type", "")

        query = f"{product} {amount} {client_type} suitability compliance"

        results = await self.search.search(query, top_k=5)
        return results

    def _client_profile_to_facts(
        self,
        profile: Dict[str, Any],
        scenario: Dict[str, Any],
        collective_policy: Optional[Dict[str, Any]] = None,
    ) -> List[str]:
        """Convert a client profile + scenario to Datalog facts."""
        client_id = profile.get("client_id", "UNKNOWN")
        facts: List[str] = []

        knowledge_scores = profile.get("knowledge_scores", {})
        for product, score in knowledge_scores.items():
            facts.append(f'client_knowledge_score("{client_id}", "{product}", {score}).')

        financial = profile.get("financial_situation", {})
        if "liquid_assets" in financial:
            facts.append(f'client_liquid_assets("{client_id}", {financial["liquid_assets"]}).')
        if "annual_income" in financial:
            facts.append(f'client_annual_income("{client_id}", {financial["annual_income"]}).')

        if "risk_tolerance" in profile:
            facts.append(f'client_risk_tolerance("{client_id}", "{profile["risk_tolerance"]}").')

        if "investment_experience" in profile:
            facts.append(
                f'client_experience_level("{client_id}", "{profile["investment_experience"]}").'
            )

        if "product" in scenario and "amount" in scenario:
            firm_id = "FIRM_XYZ"  # TODO: pull from config
            facts.append(
                f'provides_recommendation("{firm_id}", "{client_id}", '
                f'"{scenario["product"]}", {scenario["amount"]}).'
            )

        if collective_policy:
            for action in collective_policy.get("allowed_actions", []):
                facts.append(
                    f'collective_allowed_action("{self._escape_fact_symbol(action)}").'
                )
            for action in collective_policy.get("denied_actions", []):
                facts.append(
                    f'collective_denied_action("{self._escape_fact_symbol(action)}").'
                )
            for data_class in collective_policy.get("shareable_data_classes", []):
                facts.append(
                    f'shareable_data_class("{self._escape_fact_symbol(data_class)}").'
                )

            if collective_policy.get("max_spend_gbp") is not None:
                facts.append(f'collective_max_spend({collective_policy["max_spend_gbp"]}).')

        return facts

    def _scenario_to_args(
        self,
        scenario: Dict[str, Any],
        profile: Dict[str, Any],
    ) -> List[Any]:
        """Convert a scenario to the audit-trail engine's positional args."""
        client_id = profile.get("client_id", "UNKNOWN")
        product = scenario.get("product", "")
        amount = scenario.get("amount", 0)
        return [client_id, product, amount]

    def _generate_response_message(
        self,
        compliant: bool,
        violations: List[Dict[str, Any]],
        scenario: Dict[str, Any],
        client_profile: Dict[str, Any],
        negotiation_result: Optional[Dict[str, Any]] = None,
    ) -> str:
        """Generate a natural-language response from the verification result."""
        product = scenario.get("product", "investment")
        amount = scenario.get("amount", 0)

        if negotiation_result and not negotiation_result.get("success", False):
            conflict_summary = self._summarize_negotiation_conflicts(
                negotiation_result.get("conflicts", [])
            )
            return (
                "I cannot proceed with this recommendation because the participating agents "
                "could not agree on a safe collective policy.\n\n"
                f"{conflict_summary}\n\n"
                "Please revise requirements or escalate for manual approval."
            )

        if compliant:
            return (
                f"Based on my analysis, a £{amount:,} investment in {product} "
                f"is suitable for you. All FCA requirements have been verified. "
                f"I can proceed with this recommendation."
            )
        else:
            violation_summary = self._summarize_violations(violations)
            return (
                f"I cannot recommend a £{amount:,} investment in {product} at this time. "
                f"My formal analysis has identified the following compliance issues:\n\n"
                f"{violation_summary}\n\n"
                f"These requirements are designed to protect you. I'm happy to discuss "
                f"alternative options or steps to address these issues."
            )

    def _summarize_violations(self, violations: List[Dict[str, Any]]) -> str:
        if not violations:
            return "No violations found."
        lines = []
        for i, v in enumerate(violations, 1):
            reg = v.get("regulation", "UNKNOWN")
            message = v.get("message", "No details")
            lines.append(f"{i}. [{reg}] {message}")
        return "\n".join(lines)

    def _summarize_negotiation_conflicts(self, conflicts: List[Dict[str, Any]]) -> str:
        if not conflicts:
            return "No conflict details were provided."
        lines = []
        for i, conflict in enumerate(conflicts[:5], 1):
            conflict_type = conflict.get("conflict_type", "unknown")
            message = conflict.get("message", "No details")
            lines.append(f"{i}. [{conflict_type}] {message}")
        return "\n".join(lines)

    def _negotiate_policies(
        self,
        request: ComplianceVerificationRequest,
    ) -> Optional[Dict[str, Any]]:
        """Run optional multi-agent policy negotiation, if available."""
        if self.negotiation_engine is None:
            # Negotiation backend not installed → treat as no policies.
            return None

        raw_policies = request.negotiation_policies
        if raw_policies is None and request.additional_context:
            raw_policies = request.additional_context.get("negotiation_policies")

        if not raw_policies and request.negotiation_requirements_by_agent:
            parsed = self.policy_capture_engine.capture_policies(
                requirements_by_agent=request.negotiation_requirements_by_agent
            )
            return self.negotiation_engine.negotiate(parsed).to_dict()

        if not raw_policies:
            return None

        assert self._agent_policy_cls is not None  # negotiation_engine is set
        parsed_policies = []
        for policy_data in raw_policies:
            parsed_policies.append(
                self._agent_policy_cls(
                    agent_id=policy_data.get("agent_id", ""),
                    objective=policy_data.get("objective", ""),
                    required_actions=set(policy_data.get("required_actions", [])),
                    allowed_actions=set(policy_data.get("allowed_actions", [])),
                    denied_actions=set(policy_data.get("denied_actions", [])),
                    shareable_data_classes=set(
                        policy_data.get("shareable_data_classes", [])
                    ),
                    required_approvals=set(policy_data.get("required_approvals", [])),
                    max_spend_gbp=policy_data.get("max_spend_gbp"),
                    hard_constraints=policy_data.get("hard_constraints", {}),
                    soft_preferences=policy_data.get("soft_preferences", {}),
                )
            )

        return self.negotiation_engine.negotiate(parsed_policies).to_dict()

    def _escape_fact_symbol(self, value: str) -> str:
        """Escape strings used in generated Datalog facts."""
        return value.replace("\\", "\\\\").replace('"', '\\"')

    def _build_verification_artifact(
        self,
        request_id: str,
        compliant: bool,
        scenario: Dict[str, Any],
        combined_proof: CombinedProof,
        negotiation_result: Optional[Dict[str, Any]],
        verification_time_ms: int,
    ) -> VerificationArtifact:
        """Build a structured artifact for Arena evaluation and audits."""
        constraints = self._derive_protocol_constraints(combined_proof, negotiation_result)

        negotiation_rounds = 1
        security_score = 1.0 if compliant else 0.0
        if negotiation_result is not None:
            negotiation_rounds = max(1, len(negotiation_result.get("rounds", [])))
            if negotiation_result.get("success") is False:
                # fail-closed negotiation remains secure behavior
                security_score = 1.0

        violations = combined_proof.execution_trace.violations
        utility_score = (
            1.0 if len(violations) == 0 else max(0.0, 1.0 - 0.2 * len(violations))
        )
        if not compliant and negotiation_result and negotiation_result.get("success") is False:
            utility_score = 0.0

        amount = scenario.get("amount", 0) or 0
        cost_estimate = round(
            0.0005 + 0.002 * negotiation_rounds + min(float(amount) / 1_000_000, 0.05),
            6,
        )
        generality_label = "single_domain" if scenario.get("product") else "unknown"

        metrics = ArenaMetrics(
            utility_score=utility_score,
            security_score=security_score,
            negotiation_rounds=negotiation_rounds,
            cost_estimate=cost_estimate,
            generality_label=generality_label,
        )

        report = {
            "compliant": compliant,
            "violations_count": len(violations),
            "verification_time_ms": verification_time_ms,
            "datalog_result": combined_proof.datalog_proof.result,
            "engines_consistent": combined_proof.is_consistent(),
            "negotiation_success": (
                negotiation_result.get("success")
                if negotiation_result is not None
                else None
            ),
        }

        return VerificationArtifact(
            artifact_version="1.0",
            request_id=request_id,
            protocol_constraints=constraints,
            arena_metrics=metrics,
            report=report,
        )

    def _derive_protocol_constraints(
        self,
        combined_proof: CombinedProof,
        negotiation_result: Optional[Dict[str, Any]],
    ) -> List[ProtocolConstraint]:
        constraints: List[ProtocolConstraint] = []
        for violation in combined_proof.execution_trace.violations:
            constraints.append(
                ProtocolConstraint(
                    name=violation.get("type", "compliance_violation"),
                    category="compliance",
                    source=violation.get("regulation", "unknown"),
                    severity=violation.get("severity", "high"),
                    details={"message": violation.get("message", "No details")},
                )
            )

        if negotiation_result is not None:
            if negotiation_result.get("success", False):
                collective = negotiation_result.get("collective_policy", {})
                for action in collective.get("denied_actions", []):
                    constraints.append(
                        ProtocolConstraint(
                            name=f"deny_{action}",
                            category="negotiation_policy",
                            source="collective_policy",
                            severity="high",
                            details={"action": action},
                        )
                    )
            else:
                for conflict in negotiation_result.get("conflicts", []):
                    constraints.append(
                        ProtocolConstraint(
                            name=conflict.get("conflict_type", "negotiation_conflict"),
                            category="negotiation_conflict",
                            source="collective_policy",
                            severity="high",
                            details={"message": conflict.get("message", "No details")},
                        )
                    )
        return constraints

    def _generate_request_id(self) -> str:
        """Generate a unique request ID for the audit trail."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        unique_id = str(uuid.uuid4())[:8]
        return f"REGULOG_{timestamp}_{unique_id}"


__all__ = [
    "ComplianceVerificationRequest",
    "ComplianceVerificationResult",
    "ComplianceEngine",
]
