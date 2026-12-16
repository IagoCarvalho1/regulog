"""regulog-cli subcommand modules.

Each module exposes either a Typer ``app`` (for nested groups) or a single
callback registered directly on the top-level Typer app in
:mod:`regulog_cli.app`. Modules use lazy imports for any optional workspace
member they depend on so that ``regulog --help`` works even when extras are
not installed.
"""
