"""Entry-point discovery for installed rule packs.

Domain packs (separately distributed first- or third-party compliance packs) advertise themselves by declaring an entry point
in the ``regulog.rule_packs`` group::

    [project.entry-points."regulog.rule_packs"]
    "example/my-pack" = "my_pack.pack:rule_pack"

Where ``rule_pack`` is a callable returning a dict (or dataclass) describing
the pack: its identifier, version, regulation list, rule encoders. The
shape is intentionally loose at this layer — the CLI and server tighten it
in their respective views.
"""

from __future__ import annotations

import sys
from typing import Any, Callable, Dict, List

if sys.version_info >= (3, 10):
    from importlib.metadata import entry_points
else:
    from importlib_metadata import entry_points  # type: ignore[no-redef]


_GROUP = "regulog.rule_packs"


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


def get_rule_pack(name: str) -> Any:
    """Resolve a single rule pack by id and invoke its factory.

    Returns the materialised rule-pack dict (id, version, regulations,
    rules_count, verifier, scenarios, digests, …).
    """
    factories = discover_rule_packs()
    if name not in factories:
        raise KeyError(
            f"rule pack {name!r} is not registered. "
            f"Installed packs: {sorted(factories) or '(none)'}"
        )
    factory = factories[name]
    return factory() if callable(factory) else factory


__all__ = ["discover_rule_packs", "get_rule_pack"]
