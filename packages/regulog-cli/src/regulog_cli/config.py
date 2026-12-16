"""Layered configuration for regulog-cli.

Sources, in precedence order (high → low):

1. CLI flags (applied via :meth:`RegulogSettings.with_overrides`).
2. Environment variables prefixed ``REGULOG_`` (e.g. ``REGULOG_LOG_LEVEL=DEBUG``).
3. Project file ``./regulog.toml``.
4. User file ``~/.regulog/config.toml``.
5. Hard-coded defaults.

Pydantic-Settings handles 2 + 5 natively; the TOML files are merged before
construction so the ``BaseSettings`` instance only sees a single
``init_settings`` dict.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional

try:  # Python 3.11+
    import tomllib  # type: ignore[import-not-found]
except ModuleNotFoundError:  # pragma: no cover — Python 3.9/3.10
    import tomli as tomllib  # type: ignore[import-not-found,no-redef]

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class RegulogSettings(BaseSettings):
    """Top-level CLI settings."""

    log_level: str = Field(default="INFO")
    log_format: str = Field(default="text")
    proof_store: Optional[str] = Field(default=None)
    rule_pack_dir: Optional[str] = Field(default=None)
    json_output: bool = Field(default=False)

    model_config = SettingsConfigDict(
        env_prefix="REGULOG_",
        case_sensitive=False,
        extra="ignore",
    )

    def with_overrides(self, **overrides: Any) -> "RegulogSettings":
        """Return a copy with non-``None`` overrides merged on top."""
        clean = {k: v for k, v in overrides.items() if v is not None}
        if not clean:
            return self
        data = self.model_dump()
        data.update(clean)
        return RegulogSettings(**data)


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------

def _load_toml(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {}
    try:
        with open(path, "rb") as fh:
            data = tomllib.load(fh)
    except Exception:
        return {}
    # Settings live either at the top level or under a ``[regulog]`` table.
    if isinstance(data.get("regulog"), dict):
        return dict(data["regulog"])
    return {k: v for k, v in data.items() if not isinstance(v, dict)}


def load_settings(config_path: Optional[Path] = None) -> RegulogSettings:
    """Resolve a layered :class:`RegulogSettings`.

    The explicit ``config_path`` (CLI ``--config`` flag) overrides the
    project + user files when supplied, but env vars still win.
    """
    layers: Dict[str, Any] = {}

    user_path = Path.home() / ".regulog" / "config.toml"
    layers.update(_load_toml(user_path))

    project_path = Path.cwd() / "regulog.toml"
    layers.update(_load_toml(project_path))

    if config_path is not None:
        layers.update(_load_toml(config_path))

    # Pydantic-Settings env vars take precedence over what we pass as
    # initial values (the SettingsConfigDict env source ranks higher than
    # init kwargs only when explicitly configured; default ordering puts
    # init kwargs first, so we deliberately layer env vars last).
    settings = RegulogSettings(**layers)
    # Merge env vars on top by re-instantiating with no init kwargs and
    # picking each non-default field where the env-only instance differs.
    env_only = RegulogSettings()
    merged = settings.model_dump()
    for key, default in RegulogSettings().model_dump().items():
        env_value = getattr(env_only, key)
        if env_value != default:
            merged[key] = env_value
    return RegulogSettings(**merged)


__all__ = ["RegulogSettings", "load_settings"]
