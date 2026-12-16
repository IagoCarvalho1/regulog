"""Smoke test: every public module imports cleanly without side effects."""

from __future__ import annotations


def test_top_level_import() -> None:
    import regulog_runtime  # noqa: F401

    assert hasattr(regulog_runtime, "__all__")
    assert hasattr(regulog_runtime, "__version__")


def test_submodules_import() -> None:
    import regulog_runtime.artifacts  # noqa: F401
    import regulog_runtime.compliance_engine  # noqa: F401
    import regulog_runtime.engines  # noqa: F401
    import regulog_runtime.engines.souffle  # noqa: F401
    import regulog_runtime.engines.squirrel  # noqa: F401
    import regulog_runtime.generated_code  # noqa: F401
    import regulog_runtime.interfaces  # noqa: F401
    import regulog_runtime.proof_extra  # noqa: F401
    import regulog_runtime.proof_generator  # noqa: F401


def test_public_surface_present() -> None:
    import regulog_runtime as sr

    expected = {
        "ComplianceEngine",
        "ComplianceVerificationRequest",
        "ComplianceVerificationResult",
        "AuditTrailEngine",
        "DatalogEngine",
        "ExecutionEngine",
        "PythonDatalogEngine",
        "SouffleDatalogEngine",
        "SquirrelAuditEngine",
        "GeneratedDatalogCode",
        "GeneratedSquirrelCode",
        "GeneratedComplianceProof",
        "DatalogProof",
        "DerivationStep",
        "ExecutionTrace",
        "CombinedProof",
        "ProofType",
        "ProofGenerationContext",
        "LLMProofGenerator",
        "ProtocolConstraint",
        "ArenaMetrics",
        "VerificationArtifact",
        "Fact",
        "Rule",
    }
    for name in expected:
        assert hasattr(sr, name), f"regulog_runtime should export {name!r}"
        assert name in sr.__all__, f"{name!r} should appear in regulog_runtime.__all__"


def test_kernel_types_re_exported() -> None:
    """``Fact`` and ``Rule`` come straight from ``regulog_core``."""
    import regulog_core
    import regulog_runtime

    assert regulog_runtime.Fact is regulog_core.Fact
    assert regulog_runtime.Rule is regulog_core.Rule
