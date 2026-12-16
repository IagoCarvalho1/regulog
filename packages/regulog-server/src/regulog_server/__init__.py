"""regulog-server: FastAPI request-path service for the regulog toolkit.

Public surface intentionally kept narrow — the FastAPI app factory and the
settings model are the only entry points most consumers ever need::

    from regulog_server.app import create_app
    from regulog_server.settings import ServerSettings

    app = create_app(ServerSettings(persist_proofs=False))

The console script ``regulog-server`` (``regulog_server.__main__:main``) wraps
``uvicorn`` for production deployment. Proof persistence backends live in
``regulog_server.storage.proofs`` and are selected via the
``REGULOG_SERVER_PROOF_STORE`` URL.
"""

from __future__ import annotations

__version__ = "0.3.0"

__all__ = ["__version__"]
