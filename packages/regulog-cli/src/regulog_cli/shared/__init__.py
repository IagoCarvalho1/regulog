"""Shared helpers for the regulog-cli command modules."""

from __future__ import annotations

from regulog_cli.shared.discovery import require, try_import
from regulog_cli.shared.log import configure_logging
from regulog_cli.shared.output import (
    EXIT_CAPABILITY_MISSING,
    EXIT_INVALID_INPUT,
    EXIT_NON_COMPLIANT,
    EXIT_OK,
    JSON_OPTION,
    exit_with,
    print_json,
    print_rich,
    print_stderr,
)

__all__ = [
    "JSON_OPTION",
    "EXIT_OK",
    "EXIT_NON_COMPLIANT",
    "EXIT_INVALID_INPUT",
    "EXIT_CAPABILITY_MISSING",
    "configure_logging",
    "exit_with",
    "print_json",
    "print_rich",
    "print_stderr",
    "require",
    "try_import",
]
