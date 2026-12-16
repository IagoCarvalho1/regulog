# Changelog

All notable changes to `regulog-runtime` are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.3.0] - 2026-04-29

### Added

- Initial extraction of the dual-engine reasoning runtime from the legacy
  monolithic `regulog` distribution into the `regulog-runtime` workspace member.
- `regulog_runtime.interfaces` — `ExecutionEngine`, `DatalogEngine`, and
  `AuditTrailEngine` abstract base classes (migrated from
  `regulog.runtime.engines`).
- `regulog_runtime.engines.souffle.SouffleDatalogEngine` — Soufflé subprocess
  wrapper with proof tracking.
- `regulog_runtime.engines.squirrel.SquirrelAuditEngine` — Squirrel VM wrapper
  with Python fallback.
- `regulog_runtime.engines.PythonDatalogEngine` — adapter wrapping
  `regulog_core.PythonDatalogBackend` behind the `DatalogEngine` ABC.
- `regulog_runtime.proof_generator` — `LLMProofGenerator` ABC and
  `ProofGenerationContext` (migrated from `regulog.runtime.llm_generator`).
- `regulog_runtime.compliance_engine` — `ComplianceEngine`,
  `ComplianceVerificationRequest`, `ComplianceVerificationResult`.
- `regulog_runtime.proof_extra` — runtime-shaped `DatalogProof`,
  `DerivationStep`, `ExecutionTrace`, `CombinedProof`, and `ProofType`.
- `regulog_runtime.generated_code` — `GeneratedDatalogCode`,
  `GeneratedSquirrelCode`, `GeneratedComplianceProof`.
- `regulog_runtime.artifacts` — `ProtocolConstraint`, `ArenaMetrics`,
  `VerificationArtifact`.
