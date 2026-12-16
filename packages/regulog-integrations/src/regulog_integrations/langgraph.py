"""LangGraph integration for regulog.

Provides pre-built graph nodes and a complete compliance workflow.
Optional dependency: `pip install regulog-integrations[langgraph]`
"""

from typing import Dict, Any, List, Optional, TypedDict

from regulog_core import ComplianceVerifier, ClientProfile
from regulog_search import ZVectorSearchTool

from regulog_integrations.base import result_payload

try:
    from langgraph.graph import StateGraph, END
    LANGGRAPH_AVAILABLE = True
except ImportError:
    LANGGRAPH_AVAILABLE = False
    StateGraph = None
    END = None


class ComplianceState(TypedDict):
    """State schema for the compliance graph."""
    user_input: str
    client_profile: Dict[str, Any]
    regulations: List[Dict[str, Any]]
    compliance_result: Dict[str, Any]
    response: str


class ComplianceGraphBuilder:
    """Builds a LangGraph state machine for compliance verification."""

    def __init__(
        self,
        search_tool: Optional[ZVectorSearchTool] = None,
        verifier: Optional[ComplianceVerifier] = None,
    ):
        if not LANGGRAPH_AVAILABLE:
            raise ImportError("LangGraph is not installed. Install it with: pip install regulog-integrations[langgraph]")
        self.search_tool = search_tool or ZVectorSearchTool()
        self.verifier = verifier or ComplianceVerifier()

    def build(self) -> Any:
        """Build and compile the compliance graph."""
        builder = StateGraph(ComplianceState)

        async def regulation_search_node(state: ComplianceState) -> ComplianceState:
            """Retrieve relevant regulations."""
            results = await self.search_tool.search(
                state["user_input"],
                top_k=5,
                domain="financial_services",
            )
            state["regulations"] = [
                {
                    "id": r.id,
                    "title": r.title,
                    "text": r.text,
                    "domain": r.domain,
                    "authority": r.authority,
                }
                for r in results
            ]
            return state

        async def compliance_verify_node(state: ComplianceState) -> ComplianceState:
            """Run compliance verification."""
            profile_data = state.get("client_profile", {})
            profile = ClientProfile(
                knowledge_score=profile_data.get("knowledge_score", 3),
                liquid_assets=profile_data.get("liquid_assets", 0),
                age=profile_data.get("age", 35),
                risk_tolerance=profile_data.get("risk_tolerance", "medium"),
                is_retail=profile_data.get("is_retail", True),
            )
            result = await self.verifier.verify(
                scenario=state["user_input"],
                client_profile=profile,
                regulations=state.get("regulations"),
            )
            payload = result_payload(result)
            # The verifier was handed the retrieved regulations directly, so
            # record here which ones retrieval returned (issue #1).
            payload["regulations_retrieved"] = [r["id"] for r in state.get("regulations") or []]
            state["compliance_result"] = payload
            return state

        def response_format_node(state: ComplianceState) -> ComplianceState:
            """Format grounded response."""
            result = state["compliance_result"]
            lines = []
            if result["compliant"]:
                lines.append("This investment appears compliant based on current regulations.")
            elif result.get("verdict") == "escalated":
                lines.append("I cannot recommend this yet: it needs review by a person.")
                for reason in result.get("escalation_reasons") or []:
                    lines.append(f"  - {reason}")
            else:
                lines.append("I cannot recommend this investment.")
                for v in result["violations"]:
                    lines.append(f"  - {v['message']}")
            lines.append(f"Proof ID: {result['proof_id']}")
            state["response"] = "\n".join(lines)
            return state

        builder.add_node("regulation_search", regulation_search_node)
        builder.add_node("compliance_verify", compliance_verify_node)
        builder.add_node("response_format", response_format_node)

        builder.set_entry_point("regulation_search")
        builder.add_edge("regulation_search", "compliance_verify")
        builder.add_edge("compliance_verify", "response_format")
        builder.add_edge("response_format", END)

        return builder.compile()


def build_compliance_graph(
    search_tool: Optional[ZVectorSearchTool] = None,
    verifier: Optional[ComplianceVerifier] = None,
) -> Any:
    """Return a compiled compliance StateGraph.

    Usage:
        graph = build_compliance_graph()
        result = await graph.ainvoke({
            "user_input": "I want to invest in Bitcoin",
            "client_profile": {"knowledge_score": 2, "is_retail": True},
        })
        print(result["response"])
    """
    builder = ComplianceGraphBuilder(search_tool=search_tool, verifier=verifier)
    return builder.build()
