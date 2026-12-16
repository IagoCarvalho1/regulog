# regulog Runtime Engine Abstractions

**Critical Design Document**: Defines the correct abstractions for runtime compliance verification

## Purpose

Before implementing Phases 7-11, we must define the **correct abstractions** that:
1. Cleanly separate concerns
2. Enable independent testing
3. Support multiple implementations
4. Compose naturally
5. Match our existing build-time abstractions

**Design Principle**: Abstractions should make the financial advice example code feel natural and obvious.

---

## Architecture Overview

### Two Phases of regulog

```
BUILD-TIME (Implemented ✅)          RUNTIME (To Implement ⚠️)
┌─────────────────────────┐          ┌─────────────────────────┐
│ PDF Documents           │          │ User Message            │
│         ↓               │          │         ↓               │
│ PDFProcessorAgent       │          │ Intent Extraction       │
│         ↓               │          │         ↓               │
│ RuleExtractionObject    │          │ Semantic Search         │
│         ↓               │          │         ↓               │
│ RuleAggregatorAgent     │          │ LLM Proof Generation    │
│         ↓               │          │         ↓               │
│ AggregatedRulesObject   │          │ Dual-Engine Execution   │
│         ↓               │          │         ↓               │
│ ConflictResolverAgent   │          │ Compliance Response     │
│         ↓               │          │                         │
│ ResolvedRulesObject     │          │                         │
│         ↓               │          │                         │
│ LogicSynthesizerAgent   │          │                         │
│         ↓               │          │                         │
│ DatalogRulesObject      │────┐     │                         │
│                         │    │     │                         │
│ Predicate Signatures    │◄───┘     │                         │
│         ↓               │          │                         │
│ PredicateSignatureIndex │◄─────────┤ (Used at runtime)       │
│                         │          │                         │
└─────────────────────────┘          └─────────────────────────┘
```

### Key Insight

**Build-time** creates **compiled regulatory knowledge**:
- DatalogRulesObject (executable rules)
- PredicateSignatureIndex (fast lookup)
- Embedding index (semantic search)

**Runtime** uses this knowledge to:
- Find relevant regulations (semantic search)
- Generate scenario-specific proofs (LLM)
- Verify compliance (dual engines)

---

## Core Abstractions

### 1. Proof Abstraction

A proof is evidence of compliance/non-compliance with mathematical certainty.

```python
# python/regulog/runtime/proof.py

from dataclasses import dataclass
from typing import List, Dict, Any, Optional
from enum import Enum

class ProofType(Enum):
    """Type of proof generated"""
    DATALOG_DERIVATION = "datalog_derivation"
    EXECUTION_TRACE = "execution_trace"
    COMBINED = "combined"

@dataclass
class DerivationStep:
    """Single step in a logical derivation"""
    step_number: int
    conclusion: str
    rule_applied: Optional[str]
    premises: List[str]
    evaluation: Optional[str]  # e.g., "2 < 4 [TRUE]"

@dataclass
class DatalogProof:
    """Mathematical proof from Datalog derivation"""
    query: str
    result: bool  # True = proven true, False = proven false
    derivation: List[DerivationStep]
    facts_used: List[str]
    rules_used: List[str]

    def to_audit_format(self) -> Dict[str, Any]:
        """Format for regulatory audit"""
        return {
            "proof_type": "mathematical_derivation",
            "query": self.query,
            "result": self.result,
            "derivation_steps": [
                {
                    "step": step.step_number,
                    "conclusion": step.conclusion,
                    "rule": step.rule_applied,
                    "premises": step.premises
                }
                for step in self.derivation
            ],
            "certainty": "mathematical"  # Not statistical!
        }

@dataclass
class ExecutionTrace:
    """Business audit trail from Squirrel execution"""
    function_name: str
    arguments: List[Any]
    return_value: Any
    stdout: str  # Captured print statements
    checks_passed: List[str]
    checks_failed: List[str]
    violations: List[Dict[str, Any]]
    execution_time_ms: int

    def to_audit_format(self) -> Dict[str, Any]:
        """Format for regulatory audit"""
        return {
            "proof_type": "business_execution_trace",
            "function": self.function_name,
            "checks_passed": len(self.checks_passed),
            "checks_failed": len(self.checks_failed),
            "violations": self.violations,
            "execution_log": self.stdout,
            "human_readable": True
        }

@dataclass
class CombinedProof:
    """Dual-engine proof combining mathematical + business"""
    datalog_proof: DatalogProof
    execution_trace: ExecutionTrace

    def is_consistent(self) -> bool:
        """Verify both engines agree on compliance status"""
        datalog_compliant = self.datalog_proof.result
        squirrel_compliant = len(self.execution_trace.violations) == 0
        return datalog_compliant == squirrel_compliant

    def to_audit_format(self) -> Dict[str, Any]:
        """Complete regulatory audit package"""
        return {
            "mathematical_proof": self.datalog_proof.to_audit_format(),
            "business_audit_trail": self.execution_trace.to_audit_format(),
            "engines_consistent": self.is_consistent(),
            "regulatory_examination_ready": True,
            "court_defensible": True
        }
```

**Why This Abstraction?**
- Separates mathematical proof from business audit trail
- Both implement `to_audit_format()` for consistency
- `CombinedProof` ensures engines agree
- Matches the dual-engine architecture philosophy

---

### 2. Engine Interface Abstraction

Engines execute code and produce proofs. They should be stateless and composable.

```python
# python/regulog/runtime/engines.py

from abc import ABC, abstractmethod
from typing import Any, Dict, List
from .proof import DatalogProof, ExecutionTrace

class ExecutionEngine(ABC):
    """Base interface for all execution engines"""

    @abstractmethod
    async def execute(self, code: str, context: Dict[str, Any]) -> Any:
        """Execute code in given context, return result"""
        pass

    @abstractmethod
    def validate_code(self, code: str) -> bool:
        """Validate code syntax before execution"""
        pass

    @abstractmethod
    def get_version(self) -> str:
        """Get engine version for audit trail"""
        pass

class DatalogEngine(ExecutionEngine):
    """Interface for Datalog engines (Soufflé, etc.)"""

    @abstractmethod
    async def load_rules(self, rules: str) -> None:
        """Load Datalog rules"""
        pass

    @abstractmethod
    async def load_facts(self, facts: List[str]) -> None:
        """Load fact database"""
        pass

    @abstractmethod
    async def query(self, query: str) -> bool:
        """Execute query, return True/False"""
        pass

    @abstractmethod
    async def query_with_proof(self, query: str) -> DatalogProof:
        """Execute query and return proof"""
        pass

    @abstractmethod
    async def get_all_violations(self, violation_predicate: str) -> List[tuple]:
        """Query for all instances of violation predicate"""
        pass

class AuditTrailEngine(ExecutionEngine):
    """Interface for audit trail engines (Squirrel, etc.)"""

    @abstractmethod
    async def execute_function(
        self,
        code: str,
        function_name: str,
        args: List[Any]
    ) -> ExecutionTrace:
        """Execute function and capture full execution trace"""
        pass

    @abstractmethod
    def capture_output(self) -> str:
        """Capture stdout from execution"""
        pass
```

**Why This Abstraction?**
- `ExecutionEngine` base allows other engines later
- `DatalogEngine` focused on queries + proofs
- `AuditTrailEngine` focused on execution traces
- Each has a clear, single responsibility
- Easy to mock for testing

---

### 3. Generated Code Abstraction

LLMs generate code. We need a structure to represent, validate, and execute it.

```python
# python/regulog/runtime/generated_code.py

from dataclasses import dataclass
from typing import Optional, Dict, Any
from .proof import CombinedProof

@dataclass
class GeneratedDatalogCode:
    """Datalog rules generated by LLM"""
    rules: str  # Complete Datalog program
    entry_query: str  # Main query to execute (e.g., "can_recommend(...)")
    violation_predicates: List[str]  # Predicates that indicate violations
    metadata: Dict[str, Any]  # Generation context

    def validate_syntax(self) -> bool:
        """Validate Datalog syntax"""
        # Basic validation - actual implementation later
        return ":-" in self.rules and self.entry_query.strip() != ""

@dataclass
class GeneratedSquirrelCode:
    """Squirrel code generated by LLM"""
    code: str  # Complete Squirrel program
    entry_function: str  # Main function to call
    required_args: List[str]  # Expected argument names
    metadata: Dict[str, Any]  # Generation context

    def validate_syntax(self) -> bool:
        """Validate Squirrel syntax"""
        # Basic validation
        return f"function {self.entry_function}" in self.code

@dataclass
class GeneratedComplianceProof:
    """Complete compliance proof generated by LLM"""
    datalog_code: GeneratedDatalogCode
    squirrel_code: GeneratedSquirrelCode
    regulations_used: List[Dict[str, Any]]
    generation_prompt: str
    llm_model: str
    generation_timestamp: str

    def validate(self) -> bool:
        """Validate both code pieces"""
        return (
            self.datalog_code.validate_syntax() and
            self.squirrel_code.validate_syntax()
        )

    async def execute_with_engines(
        self,
        datalog_engine: DatalogEngine,
        squirrel_engine: AuditTrailEngine,
        facts: List[str],
        squirrel_args: List[Any]
    ) -> CombinedProof:
        """Execute both engines and return combined proof"""

        # Execute Datalog
        await datalog_engine.load_rules(self.datalog_code.rules)
        await datalog_engine.load_facts(facts)
        datalog_proof = await datalog_engine.query_with_proof(
            self.datalog_code.entry_query
        )

        # Execute Squirrel
        execution_trace = await squirrel_engine.execute_function(
            self.squirrel_code.code,
            self.squirrel_code.entry_function,
            squirrel_args
        )

        # Combine
        return CombinedProof(
            datalog_proof=datalog_proof,
            execution_trace=execution_trace
        )
```

**Why This Abstraction?**
- Encapsulates LLM output with metadata
- Validation before execution (safety)
- `execute_with_engines()` orchestrates dual execution
- Clear contract between generation and execution

---

### 4. LLM Proof Generator Abstraction

The LLM generates compliance proofs from regulatory context.

```python
# python/regulog/runtime/llm_generator.py

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional
from .generated_code import GeneratedComplianceProof

@dataclass
class ProofGenerationContext:
    """Context for generating compliance proof"""
    scenario: Dict[str, Any]  # User scenario (product, amount, etc.)
    regulations: List[Dict[str, Any]]  # Retrieved regulations
    client_profile: Dict[str, Any]  # Client facts
    additional_context: Optional[Dict[str, Any]] = None

class LLMProofGenerator(ABC):
    """Interface for LLM-based proof generation"""

    @abstractmethod
    async def generate_proof(
        self,
        context: ProofGenerationContext
    ) -> GeneratedComplianceProof:
        """Generate Datalog + Squirrel proof from context"""
        pass

    @abstractmethod
    async def validate_generation(
        self,
        proof: GeneratedComplianceProof
    ) -> bool:
        """Validate generated proof before execution"""
        pass

    @abstractmethod
    def get_model_info(self) -> Dict[str, str]:
        """Get LLM model information for audit trail"""
        pass

class OpenAIProofGenerator(LLMProofGenerator):
    """OpenAI-based proof generator"""

    def __init__(self, model: str = "gpt-4", api_key: Optional[str] = None):
        self.model = model
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")

    async def generate_proof(
        self,
        context: ProofGenerationContext
    ) -> GeneratedComplianceProof:
        """Generate using OpenAI API"""

        # Build prompt
        prompt = self._build_prompt(context)

        # Call LLM
        response = await self._call_openai(prompt)

        # Parse response
        datalog_code = self._extract_datalog(response)
        squirrel_code = self._extract_squirrel(response)

        return GeneratedComplianceProof(
            datalog_code=datalog_code,
            squirrel_code=squirrel_code,
            regulations_used=context.regulations,
            generation_prompt=prompt,
            llm_model=self.model,
            generation_timestamp=datetime.now().isoformat()
        )

    def _build_prompt(self, context: ProofGenerationContext) -> str:
        """Build optimized prompt for proof generation"""
        # Implementation in Phase 9
        pass
```

**Why This Abstraction?**
- Abstract interface allows multiple LLM providers
- `ProofGenerationContext` encapsulates all inputs
- Returns `GeneratedComplianceProof` (structured output)
- Validation separated from generation

---

### 5. Compliance Engine Orchestration Abstraction

The compliance engine orchestrates the entire verification flow.

```python
# python/regulog/runtime/compliance_engine.py

from dataclasses import dataclass
from typing import Optional, Dict, Any, List
from .engines import DatalogEngine, AuditTrailEngine
from .llm_generator import LLMProofGenerator, ProofGenerationContext
from .generated_code import GeneratedComplianceProof
from .proof import CombinedProof
from regulog.verification import TwoLevelSemanticSearch

@dataclass
class ComplianceVerificationRequest:
    """Request for compliance verification"""
    user_message: str
    client_profile: Dict[str, Any]
    scenario: Dict[str, Any]  # Extracted intent
    additional_context: Optional[Dict[str, Any]] = None

@dataclass
class ComplianceVerificationResult:
    """Complete compliance verification result"""
    request_id: str
    compliant: bool
    combined_proof: CombinedProof
    generated_code: GeneratedComplianceProof
    regulations_considered: List[Dict[str, Any]]
    response_message: str
    verification_time_ms: int

    def to_client_response(self) -> Dict[str, Any]:
        """Format for client-facing response"""
        return {
            "message": self.response_message,
            "compliant": self.compliant,
            "audit_trail_id": self.request_id,
            "mathematical_proof_available": True,
            "regulations_considered": len(self.regulations_considered)
        }

    def to_audit_trail(self) -> Dict[str, Any]:
        """Complete audit trail for regulators"""
        return {
            "request_id": self.request_id,
            "client_profile": "REDACTED",  # Privacy
            "regulations_considered": self.regulations_considered,
            "generated_code": {
                "datalog": self.generated_code.datalog_code.rules,
                "squirrel": self.generated_code.squirrel_code.code,
                "llm_model": self.generated_code.llm_model
            },
            "proof": self.combined_proof.to_audit_format(),
            "verification_time_ms": self.verification_time_ms
        }

class ComplianceEngine:
    """Main regulog compliance verification engine"""

    def __init__(
        self,
        semantic_search: TwoLevelSemanticSearch,
        datalog_engine: DatalogEngine,
        audit_engine: AuditTrailEngine,
        llm_generator: LLMProofGenerator
    ):
        """Initialize with all required components"""
        self.search = semantic_search
        self.datalog_engine = datalog_engine
        self.audit_engine = audit_engine
        self.llm_generator = llm_generator

    async def verify_compliance(
        self,
        request: ComplianceVerificationRequest
    ) -> ComplianceVerificationResult:
        """
        Complete compliance verification flow:
        1. Semantic search for relevant regulations
        2. LLM generates Datalog + Squirrel proof
        3. Execute both engines
        4. Combine results
        5. Generate response
        """

        start_time = time.time()
        request_id = self._generate_request_id()

        # Step 1: Semantic search
        regulations = await self._search_regulations(request)

        # Step 2: Generate proof
        generation_context = ProofGenerationContext(
            scenario=request.scenario,
            regulations=regulations,
            client_profile=request.client_profile,
            additional_context=request.additional_context
        )
        generated_proof = await self.llm_generator.generate_proof(generation_context)

        # Validate generated code
        if not generated_proof.validate():
            raise ValueError("Generated proof failed validation")

        # Step 3: Execute dual engines
        facts = self._client_profile_to_facts(request.client_profile)
        args = self._scenario_to_args(request.scenario)

        combined_proof = await generated_proof.execute_with_engines(
            datalog_engine=self.datalog_engine,
            audit_engine=self.audit_engine,
            facts=facts,
            squirrel_args=args
        )

        # Verify engines agree
        if not combined_proof.is_consistent():
            raise RuntimeError("Datalog and Squirrel engines disagree on result!")

        # Step 4: Generate response
        compliant = combined_proof.datalog_proof.result
        response_message = self._generate_response_message(
            compliant=compliant,
            violations=combined_proof.execution_trace.violations,
            scenario=request.scenario
        )

        verification_time = int((time.time() - start_time) * 1000)

        return ComplianceVerificationResult(
            request_id=request_id,
            compliant=compliant,
            combined_proof=combined_proof,
            generated_code=generated_proof,
            regulations_considered=regulations,
            response_message=response_message,
            verification_time_ms=verification_time
        )

    async def _search_regulations(
        self,
        request: ComplianceVerificationRequest
    ) -> List[Dict[str, Any]]:
        """Search for relevant regulations"""
        query = f"{request.scenario['product']} {request.scenario['amount']} {request.client_profile.get('client_type', '')}"
        results = await self.search.search(query, top_k=5)
        return results

    def _client_profile_to_facts(
        self,
        profile: Dict[str, Any]
    ) -> List[str]:
        """Convert client profile to Datalog facts"""
        # Implementation matches our example format
        pass

    def _scenario_to_args(
        self,
        scenario: Dict[str, Any]
    ) -> List[Any]:
        """Convert scenario to Squirrel function arguments"""
        pass

    def _generate_response_message(
        self,
        compliant: bool,
        violations: List[Dict[str, Any]],
        scenario: Dict[str, Any]
    ) -> str:
        """Generate natural language response"""
        # Implementation in Phase 10
        pass
```

**Why This Abstraction?**
- **Dependency injection**: Engines passed in (testable!)
- Clear separation of concerns
- `ComplianceVerificationRequest` encapsulates inputs
- `ComplianceVerificationResult` encapsulates outputs
- Both have format methods for different audiences
- Single `verify_compliance()` orchestrates everything

---

## Composition Example: Financial Advice Bot

With these abstractions, the FCA Advisory Bot becomes simple:

```python
# python/regulog/applications/fca_advisory_bot.py

from regulog.runtime import (
    ComplianceEngine,
    ComplianceVerificationRequest,
    SouffleDatalogEngine,
    SquirrelAuditEngine,
    OpenAIProofGenerator
)
from regulog.verification import TwoLevelSemanticSearch

class FCAAdvisoryBot:
    """FCA-compliant financial advisory chatbot"""

    def __init__(
        self,
        regulatory_kb_path: str,
        llm_model: str = "gpt-4"
    ):
        # Initialize components
        self.search = TwoLevelSemanticSearch.from_directory(regulatory_kb_path)
        self.datalog_engine = SouffleDatalogEngine()
        self.audit_engine = SquirrelAuditEngine()
        self.llm_generator = OpenAIProofGenerator(model=llm_model)

        # Compose into compliance engine
        self.compliance_engine = ComplianceEngine(
            semantic_search=self.search,
            datalog_engine=self.datalog_engine,
            audit_engine=self.audit_engine,
            llm_generator=self.llm_generator
        )

    async def handle_message(
        self,
        client_id: str,
        message: str
    ) -> Dict[str, Any]:
        """Handle client message with compliance verification"""

        # Extract intent
        scenario = self._extract_intent(message)

        # Get client profile
        client_profile = await self._get_client_profile(client_id)

        # Create verification request
        request = ComplianceVerificationRequest(
            user_message=message,
            client_profile=client_profile,
            scenario=scenario
        )

        # Verify compliance
        result = await self.compliance_engine.verify_compliance(request)

        # Log for audit
        await self._log_interaction(client_id, result)

        # Return client response
        return result.to_client_response()
```

**See how clean this is?**
- No complex orchestration logic
- Each abstraction has one job
- Easy to test each component
- Easy to swap implementations
- Matches the financial advice example perfectly

---

## Implementation Checklist

### Phase 7: Datalog Engine ✓ Abstractions Defined
- [ ] Implement `DatalogProof` class
- [ ] Implement `DerivationStep` class
- [ ] Implement `DatalogEngine` interface
- [ ] Implement `SouffleDatalogEngine` concrete class
- [ ] Test proof generation
- [ ] Test derivation tracking

### Phase 8: Audit Trail Engine ✓ Abstractions Defined
- [ ] Implement `ExecutionTrace` class
- [ ] Implement `AuditTrailEngine` interface
- [ ] Implement `SquirrelAuditEngine` concrete class
- [ ] Test trace capture
- [ ] Test violation extraction

### Phase 9: LLM Integration ✓ Abstractions Defined
- [ ] Implement `GeneratedDatalogCode` class
- [ ] Implement `GeneratedSquirrelCode` class
- [ ] Implement `GeneratedComplianceProof` class
- [ ] Implement `ProofGenerationContext` class
- [ ] Implement `LLMProofGenerator` interface
- [ ] Implement `OpenAIProofGenerator` concrete class
- [ ] Build prompt templates
- [ ] Test code generation
- [ ] Test validation

### Phase 10: Compliance Engine ✓ Abstractions Defined
- [ ] Implement `ComplianceVerificationRequest` class
- [ ] Implement `ComplianceVerificationResult` class
- [ ] Implement `ComplianceEngine` orchestration
- [ ] Test end-to-end flow
- [ ] Test error handling
- [ ] Test engine consistency checks

### Phase 11: FCA Advisory Bot ✓ Abstractions Defined
- [ ] Implement `FCAAdvisoryBot` class
- [ ] Implement intent extraction
- [ ] Implement client profile retrieval
- [ ] Implement response generation
- [ ] Test all three scenarios
- [ ] Verify against example documentation

---

## Testing Strategy

### Unit Tests (Per Abstraction)
```python
# Test each abstraction independently

def test_datalog_proof_to_audit_format():
    proof = DatalogProof(...)
    audit = proof.to_audit_format()
    assert audit['certainty'] == 'mathematical'

def test_combined_proof_consistency():
    # Create inconsistent proofs
    proof = CombinedProof(...)
    assert not proof.is_consistent()  # Should detect mismatch

async def test_compliance_engine_with_mocks():
    # Mock all dependencies
    mock_search = Mock(TwoLevelSemanticSearch)
    mock_datalog = Mock(DatalogEngine)
    mock_audit = Mock(AuditTrailEngine)
    mock_llm = Mock(LLMProofGenerator)

    engine = ComplianceEngine(mock_search, mock_datalog, mock_audit, mock_llm)
    result = await engine.verify_compliance(request)

    # Verify orchestration
    mock_search.search.assert_called_once()
    mock_llm.generate_proof.assert_called_once()
    # etc.
```

### Integration Tests (Composition)
```python
# Test actual implementations together

async def test_real_compliance_verification():
    # Use real engines
    search = TwoLevelSemanticSearch.from_directory("./test_kb")
    datalog = SouffleDatalogEngine()
    audit = SquirrelAuditEngine()
    llm = OpenAIProofGenerator()

    engine = ComplianceEngine(search, datalog, audit, llm)
    result = await engine.verify_compliance(scenario1_request)

    assert not result.compliant  # Scenario 1 is non-compliant
    assert len(result.combined_proof.execution_trace.violations) > 0
```

---

## Benefits of These Abstractions

### 1. **Testability**
- Mock each component independently
- Test orchestration separately from implementation
- Fast unit tests, comprehensive integration tests

### 2. **Flexibility**
- Swap Soufflé for another Datalog engine
- Support multiple LLM providers
- Add new audit trail engines

### 3. **Clarity**
- Each abstraction has one clear purpose
- Data flows are explicit
- Easy to understand and maintain

### 4. **Type Safety**
- Strong typing with dataclasses
- Clear contracts between components
- IDE support and autocomplete

### 5. **Matches Documentation**
- Financial advice example uses these abstractions naturally
- Code reads like the documentation
- Easy for contributors to understand

---

## Migration Path

These abstractions integrate with existing code:

```python
# Existing build-time abstractions
from regulog.squirrel import DatalogRulesObject
from regulog.verification import TwoLevelSemanticSearch, PredicateSignatureIndex

# New runtime abstractions
from regulog.runtime import (
    ComplianceEngine,
    DatalogEngine,
    AuditTrailEngine,
    LLMProofGenerator
)

# They compose naturally!
search = TwoLevelSemanticSearch(
    index=PredicateSignatureIndex(),  # Built at build-time
    embedding_retriever=...
)

# Used at runtime
engine = ComplianceEngine(
    semantic_search=search,  # Uses build-time index
    datalog_engine=...,
    audit_engine=...,
    llm_generator=...
)
```

---

## Next Steps

1. **Review this abstraction design** - Make sure it feels right
2. **Create the runtime package structure**:
   ```bash
   mkdir -p python/regulog/runtime
   touch python/regulog/runtime/__init__.py
   touch python/regulog/runtime/proof.py
   touch python/regulog/runtime/engines.py
   touch python/regulog/runtime/generated_code.py
   touch python/regulog/runtime/llm_generator.py
   touch python/regulog/runtime/compliance_engine.py
   ```
3. **Implement abstractions first** (just the classes, no engine logic)
4. **Write tests for abstractions** (using mocks)
5. **Then implement concrete engines** (Phases 7-8)

**Key Decision Point**: Do these abstractions feel right for building the financial advice bot?
