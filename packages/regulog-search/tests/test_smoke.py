"""Smoke tests: every public symbol imports cleanly."""

import importlib

import pytest


def test_top_level_import():
    module = importlib.import_module("regulog_search")
    assert hasattr(module, "__version__")
    assert module.__version__ == "0.3.0"


def test_public_surface_exposed():
    import regulog_search

    expected = {
        "ZVectorSearchTool",
        "RegulationResult",
        "PredicateSignature",
        "RegulationSignature",
        "extract_predicate_signature_from_datalog",
        "TwoLevelSemanticSearch",
        "SearchResult",
        "ConceptExtractor",
        "ExtractedConcepts",
        "PredicateSignatureIndex",
        "ZVectorRuleIndex",
    }
    missing = expected - set(regulog_search.__all__)
    assert not missing, f"missing public exports: {missing}"
    for name in expected:
        assert hasattr(regulog_search, name), f"{name} not importable from regulog_search"


@pytest.mark.parametrize(
    "submodule",
    [
        "regulog_search.tool",
        "regulog_search.predicate_signature",
        "regulog_search.signature_index",
        "regulog_search.concept_extractor",
        "regulog_search.two_level",
        "regulog_search.zvector_engine",
    ],
)
def test_submodule_imports(submodule):
    importlib.import_module(submodule)
