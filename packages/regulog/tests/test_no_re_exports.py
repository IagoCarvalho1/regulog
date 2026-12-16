"""The meta-package must not silently re-export sub-package symbols."""

from __future__ import annotations

import regulog

FORBIDDEN = (
    "ComplianceVerifier",
    "ClientProfile",
    "ComplianceResult",
    "RegulogEngine",
    "PythonDatalogBackend",
    "Fact",
    "Rule",
    "DatalogProof",
    "main",
    "create_app",
)


def test_no_forbidden_attributes() -> None:
    public = {name for name in dir(regulog) if not name.startswith("_")}
    leaked = public.intersection(FORBIDDEN)
    assert not leaked, f"meta-package leaked symbols: {sorted(leaked)}"


def test_only_version_is_public() -> None:
    # ``from __future__ import annotations`` leaves ``annotations`` in the
    # module namespace; it is harmless and not a re-export of anything.
    benign = {"annotations"}
    public = {name for name in dir(regulog) if not name.startswith("_")} - benign
    assert public == set(), (
        "meta-package should expose nothing public besides __version__; "
        f"found extra symbols: {sorted(public)}"
    )
