"""regulog — compliance verification for AI agents (meta-package).

This package installs the full regulog toolkit. It contains no code; it is a
deliberate empty distribution that pulls in every workspace member as a
runtime dependency.

For minimal installs, depend on the specific package you need:

    pip install regulog-core              # verification kernel only (~5 MB)
    pip install regulog-cli               # CLI + core
    pip install regulog-server            # production HTTP service

Imports are intentionally NOT re-exported here. Use the sub-package paths:

    from regulog_core import ComplianceVerifier, ClientProfile
    from regulog_cli.app import main
    from regulog_server.app import create_app
"""

from __future__ import annotations

__version__ = "0.3.0"
__all__ = ["__version__"]
