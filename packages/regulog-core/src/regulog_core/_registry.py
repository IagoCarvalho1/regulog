"""Entry-point discovery for installed rule packs.

Domain packs (separately distributed first- or third-party compliance packs) advertise themselves by declaring an entry point
in the ``regulog.rule_packs`` group::

    [project.entry-points."regulog.rule_packs"]
    "example/my-pack" = "my_pack.pack:rule_pack"

Where ``rule_pack`` is a callable returning a dict (or dataclass) describing
the pack: its identifier, version, regulation list, rule encoders. The
shape is intentionally loose at this layer — the CLI and server tighten it
in their respective views.

**Backends.** A distribution that serves many packs from another system
registers a factory in the ``regulog.rule_pack_backends`` group, keyed by a
scheme; ``get_rule_pack("<scheme>:<pack-id>")`` calls ``factory(pack_id)``.
``regulog-carveout`` registers ``carveout``, so ``carveout:uk-financial-promotion``
selects a carveout pack. A backend's pack dict may carry a ``verifier`` (a
drop-in replacement for ``ComplianceVerifier``), a ``verifier_factory``
(``**options -> verifier``) and a ``make_record`` (``result -> proof record``);
the CLI and server use them when present.
"""

from __future__ import annotations

import sys
from typing import Any, Callable, Dict, List, Optional, Tuple

if sys.version_info >= (3, 10):
    from importlib.metadata import entry_points
else:
    from importlib_metadata import entry_points  # type: ignore[no-redef]


_GROUP = "regulog.rule_packs"
_BACKEND_GROUP = "regulog.rule_pack_backends"

#: Backends regulog knows how to install, for a helpful error when one is absent.
KNOWN_BACKENDS: Dict[str, str] = {
    "carveout": (
        "install the carveout backend: `uv sync --all-packages --all-extras` in a "
        "checkout, or `pip install 'regulog[carveout]'` (needs Python 3.10+)"
    ),
}


class RulePackUnavailable(KeyError):
    """A rule pack was selected whose backend is not installed.

    ``hint`` says how to install it. A ``KeyError`` subclass, so callers that
    already catch an unknown pack keep working.
    """

    def __init__(self, message: str, hint: str = "") -> None:
        super().__init__(message)
        self.message = message
        self.hint = hint

    def __str__(self) -> str:
        return f"{self.message}; {self.hint}" if self.hint else self.message


def _select(group: str) -> List[Any]:
    eps = entry_points()
    if hasattr(eps, "select"):
        return list(eps.select(group=group))
    return list(eps.get(group, []))


def discover_rule_packs() -> Dict[str, Callable[[], Any]]:
    """Return a mapping ``{rule_pack_id: factory_callable}`` for every
    rule pack declared on the current Python path.

    The returned callable is the factory function the entry point points
    at — call it (with no args) to materialise the rule-pack dict.
    """
    out: Dict[str, Callable[[], Any]] = {}
    for ep in _select(_GROUP):
        out[ep.name] = ep.load()
    return out


def discover_rule_pack_backends() -> Dict[str, Callable[..., Any]]:
    """``{scheme: factory}`` for every backend in ``regulog.rule_pack_backends``."""
    out: Dict[str, Callable[..., Any]] = {}
    for ep in _select(_BACKEND_GROUP):
        out[ep.name] = ep.load()
    return out


def split_pack_ref(name: str) -> Tuple[Optional[str], str]:
    """``"carveout:uk-financial-promotion"`` -> ``("carveout", "uk-financial-promotion")``;
    a name with no scheme -> ``(None, name)``."""
    scheme, sep, rest = name.partition(":")
    if sep and scheme and rest and "/" not in scheme:
        return scheme, rest
    return None, name


def get_backend_rule_pack(name: str) -> Optional[Any]:
    """Materialise ``<scheme>:<pack-id>`` through its backend, or ``None`` if
    ``name`` has no scheme. Raises :class:`RulePackUnavailable` when the scheme
    is a known backend that is not installed, ``KeyError`` for an unknown one."""
    scheme, rest = split_pack_ref(name)
    if scheme is None:
        return None
    backends = discover_rule_pack_backends()
    if scheme in backends:
        return backends[scheme](rest)
    if scheme in KNOWN_BACKENDS:
        raise RulePackUnavailable(
            f"rule pack {name!r} needs the {scheme!r} backend, which is not installed",
            KNOWN_BACKENDS[scheme],
        )
    raise KeyError(
        f"rule pack backend {scheme!r} is not installed. "
        f"Installed backends: {sorted(backends) or '(none)'}"
    )


def get_rule_pack(name: str) -> Any:
    """Resolve a single rule pack by id and invoke its factory.

    Returns the materialised rule-pack dict (id, version, regulations,
    rules_count, verifier, scenarios, digests, …). ``<scheme>:<pack-id>``
    goes through the backend registered for ``scheme`` (see the module
    docstring).
    """
    factories = discover_rule_packs()
    if name not in factories:
        backend_pack = get_backend_rule_pack(name)
        if backend_pack is not None:
            return backend_pack
        raise KeyError(
            f"rule pack {name!r} is not registered. "
            f"Installed packs: {sorted(factories) or '(none)'}"
        )
    factory = factories[name]
    return factory() if callable(factory) else factory


__all__ = [
    "KNOWN_BACKENDS",
    "RulePackUnavailable",
    "discover_rule_pack_backends",
    "discover_rule_packs",
    "get_backend_rule_pack",
    "get_rule_pack",
    "split_pack_ref",
]
