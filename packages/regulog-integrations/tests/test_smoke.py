"""Smoke tests for regulog_integrations imports."""


def test_top_level_import():
    """Top-level package imports without optional deps."""
    import regulog_integrations
    assert regulog_integrations is not None
    assert regulog_integrations.__version__ == "0.3.0"
    assert "__version__" in regulog_integrations.__all__


def test_base_module_import():
    """Base ABCs are always importable."""
    from regulog_integrations.base import (
        BaseRegulogTool,
        BaseRegulogAgent,
        FrameworkAdapter,
    )
    assert BaseRegulogTool is not None
    assert BaseRegulogAgent is not None
    assert FrameworkAdapter is not None


def test_all_listing_includes_known_modules():
    """__all__ at minimum contains the version sentinel."""
    import regulog_integrations
    assert "__version__" in regulog_integrations.__all__
    # Each framework submodule appears only if its extras are installed.
    # We don't assert presence/absence of any specific framework here.
