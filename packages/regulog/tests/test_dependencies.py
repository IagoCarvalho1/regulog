"""The meta-package's pyproject.toml must enumerate every workspace member."""

from __future__ import annotations

import sys
from pathlib import Path

if sys.version_info >= (3, 11):
    import tomllib
else:  # pragma: no cover - py3.9/3.10 fallback
    import tomli as tomllib  # type: ignore[no-redef]


PYPROJECT = Path(__file__).resolve().parent.parent / "pyproject.toml"

REQUIRED_MEMBERS = (
    "regulog-core",
    "regulog-search",
    "regulog-runtime",
    "regulog-llm",
    "regulog-pipeline",
    "regulog-integrations",
    "regulog-cli",
    "regulog-server",
)

PIN = ">=0.3.0,<0.4.0"


def _load_dependencies() -> list[str]:
    data = tomllib.loads(PYPROJECT.read_text())
    return list(data["project"]["dependencies"])


def test_every_workspace_member_is_listed() -> None:
    deps = _load_dependencies()
    listed = {dep.split(">", 1)[0].split("=", 1)[0].strip() for dep in deps}
    missing = set(REQUIRED_MEMBERS) - listed
    assert not missing, f"meta-package is missing: {sorted(missing)}"


def test_every_member_uses_the_v03_pin() -> None:
    deps = _load_dependencies()
    by_name = {dep.split(">", 1)[0].split("=", 1)[0].strip(): dep for dep in deps}
    for member in REQUIRED_MEMBERS:
        spec = by_name[member]
        assert spec == f"{member}{PIN}", (
            f"{member} should be pinned as {member}{PIN!s}, got {spec!r}"
        )
