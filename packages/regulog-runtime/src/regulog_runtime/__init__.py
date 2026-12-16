"""regulog runtime — dual-engine reasoning.

The ``regulog-runtime`` distribution houses the runtime compliance
verification components:

* engine ABCs (:mod:`regulog_runtime.interfaces`)
* concrete engines (:mod:`regulog_runtime.engines`)
* LLM proof generation (:mod:`regulog_runtime.proof_generator`)
* the orchestrating :class:`ComplianceEngine`
  (:mod:`regulog_runtime.compliance_engine`)

This module re-exports the public surface so callers can do::

    from regulog_runtime import (
        ComplianceEngine,
        SouffleDatalogEngine,
        SquirrelAuditEngine,
        PythonDatalogEngine,
        DatalogProof,
    )

The cross-engine interchange types (``Fact``, ``Rule``, kernel
``DatalogProof``, ``DerivationStep``) live in :mod:`regulog_core`. The
``regulog_runtime.DatalogProof`` and ``regulog_runtime.DerivationStep``
exported here are the *engine-shaped* variants documented in
:mod:`regulog_runtime.proof_extra`.
"""

from __future__ import annotations

__version__ = "0.3.0"

# Cross-engine interchange types from the kernel — re-exported for
# convenience so callers can grab everything they need from one module.
from regulog_core.types import Fact, Rule

from regulog_runtime.artifacts import (
    ArenaMetrics,
    ProtocolConstraint,
    VerificationArtifact,
)
from regulog_runtime.compliance_engine import (
    ComplianceEngine,
    ComplianceVerificationRequest,
    ComplianceVerificationResult,
)
from regulog_runtime.engines import (
    PythonDatalogEngine,
    SouffleDatalogEngine,
    SquirrelAuditEngine,
)
from regulog_runtime.generated_code import (
    GeneratedComplianceProof,
    GeneratedDatalogCode,
    GeneratedSquirrelCode,
)
from regulog_runtime.interfaces import (
    AuditTrailEngine,
    DatalogEngine,
    ExecutionEngine,
)
from regulog_runtime.proof_extra import (
    CombinedProof,
    DatalogProof,
    DerivationStep,
    ExecutionTrace,
    ProofType,
)
from regulog_runtime.proof_generator import (
    LLMProofGenerator,
    ProofGenerationContext,
)

__all__ = [
    "__version__",
    # Kernel interchange types (re-exported from regulog_core)
    "Fact",
    "Rule",
    # Engine-shaped proof types
    "ProofType",
    "DerivationStep",
    "DatalogProof",
    "ExecutionTrace",
    "CombinedProof",
    # Engine interfaces
    "ExecutionEngine",
    "DatalogEngine",
    "AuditTrailEngine",
    # Concrete engines
    "PythonDatalogEngine",
    "SouffleDatalogEngine",
    "SquirrelAuditEngine",
    # Generated-code containers
    "GeneratedDatalogCode",
    "GeneratedSquirrelCode",
    "GeneratedComplianceProof",
    # Artifacts
    "ProtocolConstraint",
    "ArenaMetrics",
    "VerificationArtifact",
    # LLM generation
    "ProofGenerationContext",
    "LLMProofGenerator",
    # Compliance engine
    "ComplianceVerificationRequest",
    "ComplianceVerificationResult",
    "ComplianceEngine",
]
