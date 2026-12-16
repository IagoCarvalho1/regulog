"""AutoGen integration for regulog.

Registers regulog tools as AutoGen functions.
Optional dependency: `pip install regulog-integrations[autogen]`
"""

from typing import Dict, Any, List, Optional

from regulog_core import ComplianceVerifier, ClientProfile
from regulog_search import ZVectorSearchTool

try:
    from autogen import ConversableAgent, AssistantAgent
    AUTOGEN_AVAILABLE = True
except ImportError:
    AUTOGEN_AVAILABLE = False
    ConversableAgent = None
    AssistantAgent = None


def register_compliance_tools(
    agent: Any,
    search_tool: Optional[ZVectorSearchTool] = None,
    verifier: Optional[ComplianceVerifier] = None,
) -> None:
    """Register regulog compliance tools with an AutoGen ConversableAgent.

    Usage:
        assistant = ConversableAgent(name="assistant", ...)
        register_compliance_tools(assistant)
    """
    if not AUTOGEN_AVAILABLE:
        raise ImportError("AutoGen is not installed. Install it with: pip install regulog-integrations[autogen]")

    _search_tool = search_tool or ZVectorSearchTool()
    _verifier = verifier or ComplianceVerifier()

    def search_regulations(query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Search for relevant regulations."""
        import asyncio
        results = asyncio.run(_search_tool.search(query, top_k=top_k))
        return [
            {
                "id": r.id,
                "title": r.title,
                "text": r.text,
                "authority": r.authority,
            }
            for r in results
        ]

    def verify_compliance(scenario: str, client_profile: Dict[str, Any]) -> Dict[str, Any]:
        """Verify compliance for a scenario."""
        import asyncio
        profile = ClientProfile(
            knowledge_score=client_profile.get("knowledge_score", 3),
            liquid_assets=client_profile.get("liquid_assets", 0),
            age=client_profile.get("age", 35),
            risk_tolerance=client_profile.get("risk_tolerance", "medium"),
            is_retail=client_profile.get("is_retail", True),
        )
        result = asyncio.run(_verifier.verify(scenario=scenario, client_profile=profile))
        return {
            "compliant": result.compliant,
            "violations": result.violations,
            "regulations_cited": result.regulations_cited,
            "proof_id": result.proof_id,
        }

    def format_response(compliance_result: Dict[str, Any]) -> str:
        """Format a compliance result into a client-facing response."""
        lines = []
        if compliance_result.get("compliant"):
            lines.append("This investment appears compliant.")
        else:
            lines.append("I cannot recommend this investment.")
            for v in compliance_result.get("violations", []):
                lines.append(f"  - {v['message']}")
        lines.append(f"Proof ID: {compliance_result.get('proof_id', 'N/A')}")
        return "\n".join(lines)

    agent.register_function(
        function_map={
            "search_regulations": search_regulations,
            "verify_compliance": verify_compliance,
            "format_response": format_response,
        }
    )


class RegulogComplianceAssistant:
    """Pre-configured AutoGen AssistantAgent for compliance."""

    SYSTEM_MESSAGE = """You are a regulatory-aligned investment advisor.
You only make recommendations that are mathematically proven to be compliant.
You cite specific regulations in every response.

Before making any recommendation:
1. Call search_regulations to retrieve relevant regulations
2. Call verify_compliance to generate and execute a formal proof
3. Call format_response to produce the final client-facing answer

Always cite regulation IDs (e.g., PRIN_2A_4_1R, COBS_10_2_1R).
Always include the proof ID in your response.
"""

    def __init__(self, name: str = "regulog_compliance_assistant", llm_config: Optional[Dict[str, Any]] = None):
        if not AUTOGEN_AVAILABLE:
            raise ImportError("AutoGen is not installed. Install it with: pip install regulog-integrations[autogen]")
        # AutoGen 0.2.x rejects an empty dict; pass ``False`` to mean "no LLM"
        # so the adapter is usable in tests without API credentials.
        self.agent = AssistantAgent(
            name=name,
            system_message=self.SYSTEM_MESSAGE,
            llm_config=llm_config if llm_config is not None else False,
        )
        register_compliance_tools(self.agent)
