# Agent Framework

Base classes and specialized agents for regulog processing pipelines.

---

## Overview

regulog uses a multi-agent architecture where each agent produces a Squirrel Verification Object:

```mermaid
graph LR
    A[PDFProcessorAgent] --> B[RuleExtractionObject]
    B --> C[RuleAggregatorAgent]
    C --> D[AggregatedRulesObject]
    D --> E[ConflictResolverAgent]
    E --> F[ResolvedRulesObject]
    F --> G[LogicSynthesizerAgent]
    G --> H[DatalogRulesObject]
```

---

## BaseRegulogAgent

Base class for all regulog agents.

```python
from regulog_pipeline.agents import BaseRegulogAgent

class BaseRegulogAgent:
    agent_name: str
    vertical: str
    context_retriever: Optional[ContextRetriever]

    async def process(self, input_data: Any, **kwargs) -> Any
    def set_context_retriever(self, retriever: ContextRetriever) -> None
    async def get_agent_context(self, query: str, max_tokens: int) -> Dict
    def calculate_confidence(self, result: Any, context: Dict) -> float
    def format_context_for_prompt(self, context: Dict) -> str
```

### Properties

| Property | Type | Description |
|----------|------|-------------|
| `agent_name` | str | Agent identifier |
| `vertical` | str | Regulatory vertical |
| `context_retriever` | ContextRetriever | Optional context injection |

### Methods

#### process()

Main processing method (abstract, must be implemented):

```python
async def process(self, input_data: Any, **kwargs) -> SquirrelVerificationObject
```

#### set_context_retriever()

Set up context injection for the agent:

```python
agent.set_context_retriever(my_context_retriever)
```

#### get_agent_context()

Retrieve relevant patterns and examples:

```python
context = await agent.get_agent_context(
    query="extracting knowledge requirements",
    max_tokens=1000
)
```

#### calculate_confidence()

Compute confidence score for results:

```python
confidence = agent.calculate_confidence(result, context)
```

---

## AgentResult

Standard result wrapper for agent outputs.

```python
from regulog_pipeline.agents import AgentResult

@dataclass
class AgentResult:
    agent_name: str
    result_data: Any
    confidence_score: float
    processing_time_ms: int
    context_used: Dict[str, Any]
    metadata: Dict[str, Any]
```

---

## PDFProcessorAgent

Extracts rules from PDF documents.

```python
from regulog_pipeline.agents import PDFProcessorAgent

agent = PDFProcessorAgent(vertical="financial_services")

# Process a PDF
extraction = await agent.process(
    pdf_path="./regulations/fca_cobs.pdf",
    extract_metadata=True
)

# Access results
print(f"Extracted {len(extraction.rules)} rules")
for rule in extraction.rules:
    print(f"  {rule.rule_id}: {rule.rule_text[:50]}...")
```

### Constructor

```python
PDFProcessorAgent(
    vertical: str = "financial_services",
    agent_name: str = "PDFProcessorAgent",
    confidence_threshold: float = 0.5
)
```

### Process Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `pdf_path` | str \| Path | Path to PDF file |
| `extract_metadata` | bool | Extract document metadata |
| `page_range` | tuple | Optional (start, end) pages |

### Output

Returns `RuleExtractionObject` with:
- Extracted rules with confidence scores
- Document metadata
- Page and section references

---

## RuleAggregatorAgent

Aggregates rules from multiple documents.

```python
from regulog_pipeline.agents import RuleAggregatorAgent

agent = RuleAggregatorAgent(vertical="financial_services")

# Aggregate multiple extractions
aggregated = await agent.process([
    extraction1,
    extraction2,
    extraction3
])

# Check for conflicts
conflicts = aggregated.get_conflicts()
print(f"Found {len(conflicts)} conflicts")
```

### Constructor

```python
RuleAggregatorAgent(
    vertical: str = "financial_services",
    agent_name: str = "RuleAggregatorAgent",
    similarity_threshold: float = 0.85
)
```

### Process Parameters

| Parameter | Type | Description |
|-----------|------|-------------|
| `extractions` | List[RuleExtractionObject] | Objects to aggregate |
| `detect_conflicts` | bool | Enable conflict detection |
| `merge_similar` | bool | Merge similar rules |

### Output

Returns `AggregatedRulesObject` with:
- Aggregated rules (possibly merged)
- Detected conflicts
- Source document tracking

---

## ConflictResolverAgent

Resolves conflicts between rules.

```python
from regulog_pipeline.agents import ConflictResolverAgent

agent = ConflictResolverAgent(vertical="financial_services")

# Resolve conflicts
resolved = await agent.process(aggregated)

# Check resolutions
for resolution in resolved.conflict_resolutions:
    print(f"Resolved: {resolution.conflict_id}")
    print(f"  Chose: {resolution.chosen_rule_id}")
    print(f"  Reason: {resolution.resolution_rationale}")
```

### Constructor

```python
ConflictResolverAgent(
    vertical: str = "financial_services",
    agent_name: str = "ConflictResolverAgent",
    escalate_threshold: float = 0.3
)
```

### Resolution Strategies

| Strategy | Description |
|----------|-------------|
| `hierarchy` | Primary regulation over guidance |
| `recency` | More recent takes precedence |
| `specificity` | More specific rule wins |
| `manual_review` | Flag for human review |

### Output

Returns `ResolvedRulesObject` with:
- Resolved rules
- Conflict resolutions with rationale
- Items flagged for manual review

---

## QualityEvaluatorAgent

Evaluates rule set quality.

```python
from regulog_pipeline.agents import QualityEvaluatorAgent

agent = QualityEvaluatorAgent(vertical="financial_services")

# Evaluate quality
quality = await agent.process(resolved)

print(f"Coverage: {quality.coverage_score:.0%}")
print(f"Consistency: {quality.consistency_score:.0%}")
print(f"Completeness: {quality.completeness_score:.0%}")
print(f"Overall: {quality.overall_score:.0%}")
```

### Quality Metrics

| Metric | Description |
|--------|-------------|
| `coverage_score` | How much of source document is covered |
| `consistency_score` | Internal consistency of rules |
| `completeness_score` | Required elements present |
| `overall_score` | Weighted combination |

---

## LogicSynthesizerAgent

Generates Datalog rules from resolved rules.

```python
from regulog_pipeline.agents import LogicSynthesizerAgent

agent = LogicSynthesizerAgent(vertical="financial_services")

# Synthesize Datalog
datalog = await agent.process(resolved)

# Get the program
print(datalog.get_datalog_program())

# Get predicate signatures
for sig in datalog.get_predicate_signatures():
    print(f"{sig.predicate_name}/{sig.arity}")
```

### Output

Returns `DatalogRulesObject` with:
- Complete Datalog program
- Predicate signatures for indexing
- Source rule mappings

---

## Creating Custom Agents

Extend `BaseRegulogAgent` for custom processing:

```python
from regulog_pipeline.agents import BaseRegulogAgent
from regulog_pipeline.objects import SquirrelVerificationObject

class MyCustomAgent(BaseRegulogAgent):
    def __init__(self, vertical: str = "financial_services"):
        super().__init__(
            agent_name="MyCustomAgent",
            vertical=vertical
        )

    async def process(
        self,
        input_data: SquirrelVerificationObject,
        **kwargs
    ) -> SquirrelVerificationObject:
        # Validate upstream
        if not input_data.validate():
            raise ValidationError("Invalid input")

        # Query upstream data
        high_conf = input_data.query(lambda x: x.confidence > 0.8)

        # Process...
        result = self._do_processing(high_conf)

        # Return new Squirrel object
        return MyCustomObject(
            data=result,
            metadata={'upstream_summary': input_data.get_verification_state()},
            upstream_object=input_data
        )
```

---

## Agent Pipeline

Chain agents together:

```python
async def run_pipeline(pdf_path: str) -> DatalogRulesObject:
    # Stage 1: Extract
    pdf_agent = PDFProcessorAgent()
    extraction = await pdf_agent.process(pdf_path)

    # Stage 2: Aggregate (single doc, but pattern works for multiple)
    agg_agent = RuleAggregatorAgent()
    aggregated = await agg_agent.process([extraction])

    # Stage 3: Resolve
    resolver = ConflictResolverAgent()
    resolved = await resolver.process(aggregated)

    # Stage 4: Quality check
    evaluator = QualityEvaluatorAgent()
    quality = await evaluator.process(resolved)

    if quality.overall_score < 0.75:
        raise QualityThresholdError(f"Quality {quality.overall_score} below threshold")

    # Stage 5: Synthesize
    synthesizer = LogicSynthesizerAgent()
    datalog = await synthesizer.process(resolved)

    return datalog
```

---

## Context Injection

Inject domain context into agents:

```python
from regulog_pipeline.agents import ContextRetriever

# Create context retriever
retriever = ContextRetriever(
    knowledge_base="./knowledge/fca_patterns.json"
)

# Inject into agent
agent = PDFProcessorAgent()
agent.set_context_retriever(retriever)

# Agent now uses context during processing
result = await agent.process(pdf_path)
```
