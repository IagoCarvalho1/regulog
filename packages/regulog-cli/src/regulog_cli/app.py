"""Top-level Typer application + ``main()`` console-script entry point.

Every subcommand is wired here. Global flags (``--config``, ``--log-level``,
``--log-format``, ``--quiet``, ``--verbose``, ``--json``) are parsed in the
top-level callback and stashed on ``ctx.obj`` so each command can read the
resolved settings in a single line.
"""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import typer

from regulog_cli.commands import (
    doctor as doctor_cmd,
    init as init_cmd,
    process as process_cmd,
    quality as quality_cmd,
    regimes as regimes_cmd,
    replay as replay_cmd,
    rules as rules_cmd,
    scenarios as scenarios_cmd,
    verify as verify_cmd,
    version as version_cmd,
)
from regulog_cli.commands import index as index_cmd
from regulog_cli.config import RegulogSettings, load_settings
from regulog_cli.shared import configure_logging


app = typer.Typer(
    name="regulog",
    help="regulog — compliance verification for AI agents.",
    no_args_is_help=True,
    add_completion=False,
    rich_markup_mode="rich",
)


@app.callback()
def _root(
    ctx: typer.Context,
    config: Optional[Path] = typer.Option(
        None,
        "--config",
        help="Path to a TOML config file overriding ./regulog.toml + ~/.regulog/config.toml.",
    ),
    log_level: Optional[str] = typer.Option(
        None,
        "--log-level",
        help="Log level: DEBUG | INFO | WARNING | ERROR.",
    ),
    log_format: Optional[str] = typer.Option(
        None,
        "--log-format",
        help="Log format: text | json.",
    ),
    quiet: bool = typer.Option(False, "--quiet", "-q", help="Lower log level to WARNING."),
    verbose: bool = typer.Option(False, "--verbose", help="Raise log level to DEBUG."),
    json_output: bool = typer.Option(
        False,
        "--json",
        help="Emit JSON output on every subcommand that supports it.",
    ),
) -> None:
    """Resolve layered settings + configure logging once for every subcommand."""
    settings = load_settings(config)

    # CLI flag overrides (highest precedence).
    overrides: dict[str, object] = {}
    if log_level is not None:
        overrides["log_level"] = log_level.upper()
    if log_format is not None:
        overrides["log_format"] = log_format.lower()
    if quiet and not verbose:
        overrides["log_level"] = "WARNING"
    if verbose and not quiet:
        overrides["log_level"] = "DEBUG"
    if json_output:
        overrides["json_output"] = True

    settings = settings.with_overrides(**overrides)
    configure_logging(level=settings.log_level, format=settings.log_format)

    ctx.ensure_object(dict)
    ctx.obj["settings"] = settings


# ---------------------------------------------------------------------------
# Direct subcommands
# ---------------------------------------------------------------------------

app.command("verify", help="Run a one-shot compliance verification.")(verify_cmd.verify)
app.command("process", help="Process a regulatory PDF into a regulog rule set.")(
    process_cmd.process
)
app.command("quality", help="Score a regulog rule set against quality metrics.")(
    quality_cmd.quality
)
app.command("index", help="Build a zvec semantic index from a regulation corpus.")(
    index_cmd.index
)
app.command("replay", help="Re-run a stored proof and report whether it reproduces.")(
    replay_cmd.replay
)
app.command("init", help="Scaffold a new regulog compliance project.")(init_cmd.init)
app.command("doctor", help="Health-check installed regulog components.")(doctor_cmd.doctor)
app.command("version", help="Print regulog-cli + workspace member versions.")(
    version_cmd.version
)


# ---------------------------------------------------------------------------
# Subcommand groups
# ---------------------------------------------------------------------------

app.add_typer(rules_cmd.app, name="rules", help="Manage rule packs (pack/sign/verify/show/list).")
app.add_typer(
    scenarios_cmd.app,
    name="scenarios",
    help="List + run installed scenario suites.",
)
app.add_typer(
    regimes_cmd.app,
    name="regimes",
    help="Inspect regulatory regimes derived from installed rule packs.",
)


def main() -> None:
    """Console-script entry point.

    Wraps Typer's invocation so that ``SystemExit`` codes propagate cleanly
    out of the wheel-installed ``regulog`` binary.
    """
    app()


# Exposed so tests can import the configured settings type without circulars.
__all__ = ["app", "main", "RegulogSettings"]
