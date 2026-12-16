"""LangChain integration for regulog.

Wraps regulog components as LangChain BaseTool subclasses.
Optional dependency: `pip install regulog-integrations[langchain]`
"""

from typing import Dict, Any, List, Optional

from regulog_integrations.base import BaseRegulogTool  # noqa: F401  (re-exported for parity)
from regulog_integrations.base import result_payload
from regulog_core import ComplianceVerifier, ClientProfile, PythonDatalogBackend, Fact, Rule  # noqa: F401
from regulog_search import ZVectorSearchTool

try:
    from langchain.tools import BaseTool
    from langchain_core.runnables import RunnableLambda, RunnableSequence
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False
    BaseTool = object
    RunnableLambda = None
    RunnableSequence = None


class RegulogComplianceTool(BaseTool if LANGCHAIN_AVAILABLE else object):
    """LangChain tool that verifies compliance for an investment scenario.

    Input: scenario (str), client_profile (dict)
    Output: ComplianceResult dict
    """

    name: str = "regulog_compliance"
    description: str = (
        "Verify whether an investment scenario is compliant with regulations. "
        "Input should include 'scenario' (str) and optionally 'client_profile' (dict) "
        "with keys: knowledge_score, liquid_assets, age, risk_tolerance, is_retail, "
        "and 'regulations' (list of {id, text}) to check against. Act only if the "
        "result's 'compliant' is true; 'verdict' is released, blocked or escalated."
    )

    def __init__(self, verifier: Optional[ComplianceVerifier] = None):
        if not LANGCHAIN_AVAILABLE:
            raise ImportError("LangChain is not installed. Install it with: pip install regulog-integrations[langchain]")
        super().__init__()
        self._verifier = verifier or ComplianceVerifier()

    async def _arun(self, **kwargs: Any) -> Dict[str, Any]:
        scenario = kwargs.get("scenario", "")
        profile_data = kwargs.get("client_profile", {})
        profile = ClientProfile(
            knowledge_score=profile_data.get("knowledge_score", 3),
            liquid_assets=profile_data.get("liquid_assets", 0),
            age=profile_data.get("age", 35),
            risk_tolerance=profile_data.get("risk_tolerance", "medium"),
            is_retail=profile_data.get("is_retail", True),
        )
        result = await self._verifier.verify(
            scenario=scenario,
            client_profile=profile,
            regulations=kwargs.get("regulations"),
        )
        return result_payload(result)

    def _run(self, **kwargs: Any) -> Dict[str, Any]:
        import asyncio
        return asyncio.run(self._arun(**kwargs))

    async def run(
        self,
        scenario: str,
        client_profile: Optional[Dict[str, Any]] = None,
        regulations: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, Any]:
        """Convenience async entry point.

        Pass the ``regulations`` to check. Without them the verifier has no
        rules and the verdict is ``escalated`` (it fails closed).
        """
        return await self._arun(
            scenario=scenario, client_profile=(client_profile or {}), regulations=regulations,
        )


class RegulogRegulationRetriever(BaseTool if LANGCHAIN_AVAILABLE else object):
    """LangChain tool that retrieves relevant regulations for a query.

    Input: query (str), top_k (int)
    Output: list of regulation dicts
    """

    name: str = "regulog_regulation_retriever"
    description: str = (
        "Retrieve relevant financial regulations for a given query. "
        "Input should include 'query' (str) and optionally 'top_k' (int, default=5)."
    )

    def __init__(self, search_tool: Optional[ZVectorSearchTool] = None):
        if not LANGCHAIN_AVAILABLE:
            raise ImportError("LangChain is not installed. Install it with: pip install regulog-integrations[langchain]")
        super().__init__()
        self._search_tool = search_tool or ZVectorSearchTool()

    async def _arun(self, **kwargs: Any) -> List[Dict[str, Any]]:
        query = kwargs.get("query", "")
        top_k = kwargs.get("top_k", 5)
        results = await self._search_tool.search(query, top_k=top_k)
        return [
            {
                "id": r.id,
                "title": r.title,
                "text": r.text,
                "domain": r.domain,
                "rule_type": r.rule_type,
                "authority": r.authority,
                "relevance_score": r.relevance_score,
            }
            for r in results
        ]

    def _run(self, **kwargs: Any) -> List[Dict[str, Any]]:
        import asyncio
        return asyncio.run(self._arun(**kwargs))

    async def run(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Convenience async entry point."""
        return await self._arun(query=query, top_k=top_k)


class RegulogDatalogExecutor(BaseTool if LANGCHAIN_AVAILABLE else object):
    """LangChain tool that executes a Datalog program against facts.

    Input: datalog_code (str), facts (list of strings)
    Output: proof result dict
    """

    name: str = "regulog_datalog_executor"
    description: str = (
        "Execute a Datalog proof program against ground facts. "
        "Input should include 'datalog_code' (str) and 'facts' (list of strings like 'client_profile(3, 50000, 35, medium, retail)')."
    )

    def __init__(self):
        if not LANGCHAIN_AVAILABLE:
            raise ImportError("LangChain is not installed. Install it with: pip install regulog-integrations[langchain]")
        super().__init__()

    def _run(self, **kwargs: Any) -> Dict[str, Any]:
        datalog_code = kwargs.get("datalog_code", "")
        fact_strings = kwargs.get("facts", [])

        backend = PythonDatalogBackend()
        for fs in fact_strings:
            line = fs.strip()
            if not line.endswith("."):
                line = line + "."
            backend.parse(line)
        backend.parse(datalog_code)
        proof = backend.run()
        return {
            "violations": proof.violations,
            "derived_facts": [str(f) for f in proof.derived_facts],
            "facts": [str(f) for f in proof.facts],
        }

    async def run(self, datalog_code: str, facts: List[str]) -> Dict[str, Any]:
        """Convenience async entry point."""
        return self._run(datalog_code=datalog_code, facts=facts)


class RegulogComplianceChain:
    """Pre-built LangChain Runnable: retriever → verifier → formatter."""

    def __init__(
        self,
        retriever: Optional[RegulogRegulationRetriever] = None,
        verifier: Optional[RegulogComplianceTool] = None,
    ):
        if not LANGCHAIN_AVAILABLE or RunnableSequence is None:
            raise ImportError("LangChain is not installed. Install it with: pip install regulog-integrations[langchain]")
        self.retriever = retriever or RegulogRegulationRetriever()
        self.verifier = verifier or RegulogComplianceTool()

    def __call__(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Run the chain synchronously."""
        import asyncio
        return asyncio.run(self.arun(inputs))

    async def arun(self, inputs: Dict[str, Any]) -> Dict[str, Any]:
        """Run the chain asynchronously."""
        scenario = inputs.get("scenario", "")
        client_profile = inputs.get("client_profile", {})

        # Step 1: Retrieve regulations
        regulations = await self.retriever.run(query=scenario, top_k=5)

        # Step 2: Verify compliance
        result = await self.verifier.run(
            scenario=scenario, client_profile=client_profile, regulations=regulations,
        )
        result["regulations_retrieved"] = [r["id"] for r in regulations]

        # Step 3: Format response
        response_lines = []
        if result["compliant"]:
            response_lines.append("This investment appears compliant.")
        elif result.get("verdict") == "escalated":
            response_lines.append("I cannot recommend this yet: it needs review by a person.")
            for reason in result.get("escalation_reasons") or []:
                response_lines.append(f"  - {reason}")
        else:
            response_lines.append("I cannot recommend this investment.")
            for v in result["violations"]:
                response_lines.append(f"  - {v['message']}")

        response_lines.append(f"Regulations cited: {', '.join(result['regulations_cited'][:3])}")
        response_lines.append(f"Proof ID: {result['proof_id']}")

        return {
            "response": "\n".join(response_lines),
            "regulations": regulations,
            **result,
        }
