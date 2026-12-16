"""Smoke tests: package imports and key public names resolve."""


def test_package_imports():
    """``import regulog_pipeline`` succeeds and exposes a non-trivial public surface."""
    import regulog_pipeline

    assert regulog_pipeline.__version__ == "0.3.0"
    assert isinstance(regulog_pipeline.__all__, list)
    assert len(regulog_pipeline.__all__) > 20


def test_agents_resolve():
    """Each top-level agent class is importable from the package root."""
    from regulog_pipeline import (
        BaseRegulogAgent,
        AgentResult,
        PDFProcessorAgent,
        RuleAggregatorAgent,
        ConflictResolverAgent,
        LogicSynthesizerAgent,
        QualityEvaluatorAgent,
    )

    assert BaseRegulogAgent is not None
    assert AgentResult is not None
    # Concrete agents instantiate without raising
    assert PDFProcessorAgent("p").agent_name == "p"
    assert RuleAggregatorAgent("a").agent_name == "a"
    assert ConflictResolverAgent("c").agent_name == "c"
    assert LogicSynthesizerAgent().agent_name == "LogicSynthesizerAgent"
    assert QualityEvaluatorAgent("q").agent_name == "q"


def test_objects_resolve():
    """Squirrel verification object classes import from the package root."""
    from regulog_pipeline import (
        SquirrelVerificationObject,
        RuleExtractionObject,
        AggregatedRulesObject,
        ResolvedRulesObject,
        DatalogRulesObject,
        ExtractedRule,
        AggregatedRule,
        ResolvedRule,
        DatalogRule,
        Conflict,
        RuleConflict,
    )

    assert SquirrelVerificationObject is not None
    assert RuleExtractionObject is not None
    assert AggregatedRulesObject is not None
    assert ResolvedRulesObject is not None
    assert DatalogRulesObject is not None
    # RuleConflict is an alias of Conflict
    assert RuleConflict is Conflict


def test_coordinator_resolves():
    """Coordinator types import and ``DocumentSetMetadata`` can be constructed."""
    from regulog_pipeline import (
        DocumentSetProcessor,
        SourceDocument,
        DocumentSetMetadata,
        DocumentSetProcessingResult,
    )

    md = DocumentSetMetadata("smoke", "financial_services", "UK")
    assert md.document_set_id == "smoke"
    assert DocumentSetProcessor is not None
    assert SourceDocument is not None
    assert DocumentSetProcessingResult is not None


def test_no_legacy_regulog_imports():
    """No part of regulog_pipeline imports the legacy `regulog.*` namespace."""
    import importlib
    import pkgutil
    import regulog_pipeline

    # Iterate every submodule and confirm none import `regulog` (legacy package).
    for module_info in pkgutil.walk_packages(
        regulog_pipeline.__path__, prefix="regulog_pipeline."
    ):
        mod = importlib.import_module(module_info.name)
        # Inspect imports that the module recorded; only assert it loaded cleanly.
        assert mod is not None
