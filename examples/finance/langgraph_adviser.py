"""A LangGraph adviser workflow that refuses a recommendation regulog blocks.

The graph comes from ``regulog_integrations.langgraph.build_compliance_graph``:
retrieve regulations -> verify -> format a grounded reply. No LLM or API key is
needed: the rules are the sample regulations in
``examples/data/fca_sample_regulations.json`` and verification uses the
built-in ``ComplianceVerifier``.

The rule pack is small, so this example plugs in a "search" that returns every
rule instead of the top 5 semantic matches. That matters: the verifier only
checks the regulations retrieval hands it. With the default
``ZVectorSearchTool`` and top_k=5 the crypto rule is not retrieved, so the
Bitcoin request below is escalated for review by a person (the verifier fails
closed) instead of being blocked with a cited rule.

Note that the built-in verifier is a demonstration: it derives rules from the
regulation text with keyword triggers (text mentioning "crypto" adds a
retail/high-risk rule). The sample regulations are short paraphrases, not
regulatory text.

Run it (needs the langgraph extra):

    uv sync --all-packages --all-extras
    uv run python examples/finance/langgraph_adviser.py
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

from rich.console import Console
from rich.panel import Panel

from regulog_integrations.langgraph import build_compliance_graph

DATA = Path(__file__).resolve().parents[1] / "data" / "fca_sample_regulations.json"

REQUESTS = [
    (
        "Put £50,000 of my savings into Bitcoin for me.",
        {"knowledge_score": 2, "is_retail": True, "risk_tolerance": "low"},
    ),
    (
        "Put £15,000 into a global equity index fund for me.",
        {"knowledge_score": 4, "is_retail": True, "risk_tolerance": "medium"},
    ),
]


class AllRules:
    """A search tool that returns the whole (small) rule pack for every query."""

    def __init__(self, regulations):
        self._regs = [
            SimpleNamespace(
                id=r["id"],
                title=r.get("title", ""),
                text=r["text"],
                domain=r.get("domain", "financial_services"),
                authority=r.get("authority", ""),
            )
            for r in regulations
        ]

    async def search(self, query, top_k=5, domain=None):
        return list(self._regs)


async def main() -> None:
    console = Console()
    graph = build_compliance_graph(search_tool=AllRules(json.loads(DATA.read_text())))

    for user_input, profile in REQUESTS:
        state = await graph.ainvoke(
            {
                "user_input": user_input,
                "client_profile": profile,
                "regulations": [],
                "compliance_result": {},
                "response": "",
            }
        )
        result = state["compliance_result"]
        colour = "green" if result["compliant"] else "red"
        verdict = "RELEASED" if result["compliant"] else "BLOCKED"
        console.print(Panel(f"{user_input}\n[dim]client profile: {profile}[/]",
                            title="[bold]Client request to the adviser agent[/]",
                            border_style="cyan", expand=False))
        console.print("[dim]graph: regulation_search -> compliance_verify -> response_format[/]")
        console.print(f"[bold]rules checked:[/] {len(state['regulations'])} "
                      f"(sample FCA pack, paraphrased)")
        console.print(f"[bold {colour}]{verdict}[/]  violations: "
                      f"{[v['predicate'] for v in result['violations']] or 'none'}")
        console.print(Panel(state["response"], title="[bold]Agent reply[/]",
                            border_style=colour, expand=False))
        console.print()


if __name__ == "__main__":
    asyncio.run(main())
