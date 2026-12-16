"""Smoke test: every public module imports cleanly without side effects."""

from __future__ import annotations


def test_top_level_import() -> None:
    import regulog_llm  # noqa: F401

    assert hasattr(regulog_llm, "__all__")
    assert hasattr(regulog_llm, "__version__")


def test_submodules_import() -> None:
    import regulog_llm.ollama  # noqa: F401
    import regulog_llm.openai  # noqa: F401
    import regulog_llm.prompts  # noqa: F401


def test_public_surface_present() -> None:
    import regulog_llm as sl

    expected = {
        "OpenAIProofGenerator",
        "CompliancePromptBuilder",
        "OllamaAdapter",
        "OllamaMessage",
    }
    for name in expected:
        assert hasattr(sl, name), f"regulog_llm should export {name!r}"
        assert name in sl.__all__, f"{name!r} should appear in regulog_llm.__all__"
