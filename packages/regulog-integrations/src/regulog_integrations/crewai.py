"""CrewAI integration for regulog.

Wraps regulog as CrewAI Agent + Task + Crew.
Optional dependency: `pip install regulog-integrations[crewai]`
"""

from typing import Dict, Any, List, Optional

from regulog_core import ComplianceVerifier, ClientProfile  # noqa: F401
from regulog_search import ZVectorSearchTool

try:
    from crewai import Agent, Task, Crew
    CREWAI_AVAILABLE = True
except ImportError:
    CREWAI_AVAILABLE = False
    Agent = None
    Task = None
    Crew = None


class ComplianceAgent:
    """CrewAI Agent pre-configured for regulatory compliance."""

    DEFAULT_ROLE = "Regulatory Compliance Advisor"
    DEFAULT_GOAL = (
        "Ensure all investment recommendations are mathematically proven compliant "
        "with applicable financial regulations."
    )
    DEFAULT_BACKSTORY = (
        "You are a senior compliance officer with deep expertise in FCA regulations. "
        "You never make recommendations without verifying them against formal proofs. "
        "You cite specific regulation IDs in every response."
    )

    def __init__(
        self,
        role: Optional[str] = None,
        goal: Optional[str] = None,
        backstory: Optional[str] = None,
        llm: Optional[Any] = None,
        tools: Optional[List[Any]] = None,
    ):
        if not CREWAI_AVAILABLE:
            raise ImportError("CrewAI is not installed. Install it with: pip install regulog-integrations[crewai]")
        self.agent = Agent(
            role=role or self.DEFAULT_ROLE,
            goal=goal or self.DEFAULT_GOAL,
            backstory=backstory or self.DEFAULT_BACKSTORY,
            verbose=True,
            allow_delegation=False,
            llm=llm,
            tools=tools or [],
        )


class RegulationSearchTask:
    """CrewAI Task that searches regulations using regulog."""

    def __init__(self, search_tool: Optional[ZVectorSearchTool] = None, agent: Optional[Any] = None):
        if not CREWAI_AVAILABLE:
            raise ImportError("CrewAI is not installed. Install it with: pip install regulog-integrations[crewai]")
        self.search_tool = search_tool or ZVectorSearchTool()
        self.task = Task(
            description=(
                "Search for relevant financial regulations based on the user's investment scenario. "
                "Return the top 5 most relevant regulations with their IDs, titles, and full text."
            ),
            expected_output="A list of relevant regulation objects with id, title, text, and authority.",
            agent=agent,
        )


class ComplianceVerifyTask:
    """CrewAI Task that runs Datalog compliance verification."""

    def __init__(self, verifier: Optional[ComplianceVerifier] = None, agent: Optional[Any] = None):
        if not CREWAI_AVAILABLE:
            raise ImportError("CrewAI is not installed. Install it with: pip install regulog-integrations[crewai]")
        self.verifier = verifier or ComplianceVerifier()
        self.task = Task(
            description=(
                "Verify compliance of the investment scenario against the retrieved regulations. "
                "Build Datalog facts from the client profile and scenario, run forward-chaining inference, "
                "and report any violations with regulation citations and proof ID."
            ),
            expected_output="A compliance result with compliant (bool), violations (list), and proof_id (str).",
            agent=agent,
        )


class ComplianceCrew:
    """Pre-built CrewAI Crew for compliance verification.

    Pass ``llm=`` to inject a stub LLM in tests, or to swap the model used by
    the underlying compliance agent without subclassing.
    """

    def __init__(
        self,
        search_tool: Optional[ZVectorSearchTool] = None,
        verifier: Optional[ComplianceVerifier] = None,
        llm: Optional[Any] = None,
    ):
        if not CREWAI_AVAILABLE:
            raise ImportError("CrewAI is not installed. Install it with: pip install regulog-integrations[crewai]")
        self.compliance_agent = ComplianceAgent(llm=llm)
        self.search_task = RegulationSearchTask(search_tool=search_tool, agent=self.compliance_agent.agent)
        self.verify_task = ComplianceVerifyTask(verifier=verifier, agent=self.compliance_agent.agent)
        self.crew = Crew(
            agents=[self.compliance_agent.agent],
            tasks=[self.search_task.task, self.verify_task.task],
            verbose=True,
        )

    def kickoff(self, inputs: Optional[Dict[str, Any]] = None) -> Any:
        """Run the crew."""
        return self.crew.kickoff(inputs=inputs)
