"""Claude Agent SDK integration for regulog.

Exposes regulog components as Claude Agent SDK tools and MCP server wrappers.
Optional dependency: `pip install regulog-integrations[claude]`
"""

from typing import Dict, Any, List, Optional, Callable

from regulog_integrations.base import result_payload
from regulog_core import ComplianceVerifier, ClientProfile
from regulog_search import ZVectorSearchTool

try:
    from regulog_integrations.agent_sdk_config import RegulogAgentOptions
    CLAUDE_SDK_AVAILABLE = True
except ImportError:
    CLAUDE_SDK_AVAILABLE = False
    RegulogAgentOptions = None


def regulog_tool(func: Callable) -> Callable:
    """Decorator that marks a function as a regulog SDK tool.

    This is a lightweight wrapper that adds metadata. When the Claude Agent SDK
    is available, it can be combined with the SDK's @tool decorator.
    """
    func._is_regulog_tool = True  # type: ignore
    return func


class RegulogMcpServer:
    """Creates an MCP server from regulog tools for use with Claude Code.

    This is a stub implementation. When the MCP SDK is available, it can be
    wired to create a real MCP server instance.
    """

    def __init__(
        self,
        search_tool: Optional[ZVectorSearchTool] = None,
        verifier: Optional[ComplianceVerifier] = None,
    ):
        self.search_tool = search_tool or ZVectorSearchTool()
        # Without regulations a verifier has nothing to check, so the default
        # one retrieves from the same search tool (and fails closed on a miss).
        self.verifier = verifier or ComplianceVerifier(search_tool=self.search_tool)
        self._tools: Dict[str, Callable] = {}
        self._register_tools()

    def _register_tools(self) -> None:
        """Register regulog tools as MCP-compatible callables."""

        @regulog_tool
        async def regulation_search(query: str, top_k: int = 5) -> List[Dict[str, Any]]:
            """Search for relevant financial regulations."""
            results = await self.search_tool.search(query, top_k=top_k)
            return [
                {
                    "id": r.id,
                    "title": r.title,
                    "text": r.text,
                    "authority": r.authority,
                }
                for r in results
            ]

        @regulog_tool
        async def compliance_verify(scenario: str, client_profile: Dict[str, Any]) -> Dict[str, Any]:
            """Verify compliance for an investment scenario."""
            profile = ClientProfile(
                knowledge_score=client_profile.get("knowledge_score", 3),
                liquid_assets=client_profile.get("liquid_assets", 0),
                age=client_profile.get("age", 35),
                risk_tolerance=client_profile.get("risk_tolerance", "medium"),
                is_retail=client_profile.get("is_retail", True),
            )
            result = await self.verifier.verify(scenario=scenario, client_profile=profile)
            return result_payload(result)

        @regulog_tool
        async def grounded_response(compliance_result: Dict[str, Any]) -> str:
            """Generate a client-facing response grounded in proof elements."""
            lines = []
            if compliance_result.get("compliant"):
                lines.append("This investment appears compliant based on current regulations.")
            elif compliance_result.get("verdict") == "escalated":
                lines.append("I cannot recommend this yet: it needs review by a person.")
                for reason in compliance_result.get("escalation_reasons", []):
                    lines.append(f"  - {reason}")
            else:
                lines.append("I cannot recommend this investment.")
                for v in compliance_result.get("violations", []):
                    cited = v.get("regulation_ids") or compliance_result.get("regulations_cited") or ["REGULATION"]
                    lines.append(f"[{', '.join(cited)}] {v['message']}")
            lines.append(f"Proof ID: {compliance_result.get('proof_id', 'N/A')}")
            return "\n".join(lines)

        self._tools = {
            "regulation_search": regulation_search,
            "compliance_verify": compliance_verify,
            "grounded_response": grounded_response,
        }

    def get_tools(self) -> Dict[str, Callable]:
        """Return registered tool callables."""
        return self._tools.copy()


__all__ = [
    "RegulogAgentOptions",
    "regulog_tool",
    "RegulogMcpServer",
]
