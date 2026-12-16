# regulog-server

FastAPI request-path service for the regulog compliance toolkit.

`regulog-server` is the production HTTP front-end for [`regulog-core`](../regulog-core).
It exposes the verification kernel as a REST API designed for inline,
cryptoasset-style compliance checks at sub-10 millisecond p50 latency. The
request path is deterministic — no LLM, no PDF parsing, no embedding lookup
unless explicitly enabled — and the result is a content-addressable proof
record that can be replayed long after the verdict was emitted.

## Installation

> **Not yet on PyPI.** Install from a source checkout: `uv sync --all-packages`
> at the repo root, or `pip install -e packages/regulog-server`. The `pip install` lines
> below show the intended package and extras names.

```bash
pip install regulog-server                     # FastAPI + filesystem proof store
pip install "regulog-server[s3]"               # add S3 proof persistence
pip install "regulog-server[postgres]"         # add Postgres proof persistence
pip install "regulog-server[tracing]"          # add OpenTelemetry instrumentation
```

## Running

```bash
regulog-server --host 0.0.0.0 --port 8080
# or:
python -m regulog_server --port 8080
```

Environment variables (all prefixed `REGULOG_SERVER_`):

| Variable | Default | Purpose |
| --- | --- | --- |
| `REGULOG_SERVER_BIND_HOST` | `0.0.0.0` | Bind address |
| `REGULOG_SERVER_BIND_PORT` | `8080` | Bind port |
| `REGULOG_SERVER_LOG_LEVEL` | `INFO` | Logging level |
| `REGULOG_SERVER_LOG_FORMAT` | `json` | `json` or `text` |
| `REGULOG_SERVER_PROOF_STORE` | `fs:///tmp/regulog/proofs` | `fs://`, `s3://`, or `postgres://` URL |
| `REGULOG_SERVER_PERSIST_PROOFS` | `true` | Default for unspecified `persist` flags |
| `REGULOG_SERVER_BATCH_CONCURRENCY` | `16` | Bound for `asyncio.gather` in batch endpoint |
| `REGULOG_SERVER_AUTH_MODE` | `none` | `none`, `bearer`, or `mtls` |
| `REGULOG_SERVER_AUTH_TOKEN` | `None` | Required when `auth_mode=bearer` |
| `REGULOG_SERVER_MTLS_TRUSTED_PROXIES` | `[]` | Required when `auth_mode=mtls`: proxy IPs/CIDRs (JSON list) whose `X-Client-Cert` is believed |
| `REGULOG_SERVER_MTLS_PROXY_SECRET` | `None` | Optional shared secret the proxy sends in `X-Regulog-Proxy-Secret` |
| `REGULOG_SERVER_MTLS_ALLOWED_FINGERPRINTS` | `[]` | Optional SHA-256 fingerprints of client certificates to admit (JSON list) |
| `REGULOG_SERVER_ALLOW_EMPTY_PACK_SET` | `false` | Allow `/v1/readyz` to return 200 with no installed packs |
| `REGULOG_SERVER_CORS_ORIGINS` | `[]` | Permitted origins (JSON list) |

## Authentication and the mtls trust model

`auth_mode=none` (the default) admits every caller: run it only on a trusted
network or behind your own authenticating proxy.

In `auth_mode=mtls`, TLS with client certificates terminates at your reverse
proxy, which forwards the verified certificate in `X-Client-Cert`. The server
cannot see the TLS handshake, so the header is only as trustworthy as the hop
that set it:

- The header is accepted only when the TCP peer is in
  `REGULOG_SERVER_MTLS_TRUSTED_PROXIES`. With that list empty, mtls mode refuses
  every request (500, misconfigured).
- Optionally, require a shared secret from the proxy
  (`REGULOG_SERVER_MTLS_PROXY_SECRET`, sent as `X-Regulog-Proxy-Secret`) and pin
  client certificates by SHA-256 fingerprint
  (`REGULOG_SERVER_MTLS_ALLOWED_FINGERPRINTS`; the header must carry the PEM, URL-encoded
  is fine, as with nginx `$ssl_client_escaped_cert`).
- The proxy must strip any `X-Client-Cert` sent by the client, and the server port
  must not be reachable except through the proxy.

Health and metrics endpoints stay public in every mode.

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `POST` | `/v1/verify` | Single verification |
| `POST` | `/v1/verify:batch` | Concurrent batch verification |
| `GET`  | `/v1/proofs/{id}` | Fetch a stored proof record |
| `POST` | `/v1/proofs/{id}/replay` | Re-evaluate a stored proof and compare verdicts |
| `GET`  | `/v1/rule-packs` | List entry-point-discoverable rule packs |
| `GET`  | `/v1/rule-packs/{id}` | Pack metadata + (truncated) rule list |
| `GET`  | `/v1/regimes` | Jurisdictions / authorities across installed packs |
| `GET`  | `/v1/healthz` | Liveness |
| `GET`  | `/v1/readyz` | Readiness — packs discoverable + proof store reachable |
| `GET`  | `/v1/metrics` | Prometheus exposition |

OpenAPI spec is served at `/openapi.json`.

## Architecture invariants

- **No LLM in the request path.** Proof generation and PDF ingestion are batch
  / offline workers, not part of `regulog-server`.
- **Async-first.** Every endpoint is `async`; verification runs cooperatively.
- **Pluggable proof persistence.** `FileSystemProofStore`, `S3ProofStore`, and
  `PostgresProofStore` all conform to the `ProofStore` ABC in
  `regulog_server.storage.proofs`.
- **Lightweight boot.** `regulog_server.app.create_app()` is importable in well
  under 500 ms — no eager LLM clients, no embedding model loads, no rule-pack
  factory invocations until a request asks for one.

## Programmatic use

```python
from regulog_server.app import create_app
from regulog_server.settings import ServerSettings

app = create_app(ServerSettings(persist_proofs=False))
# pass `app` to uvicorn, or to httpx.AsyncClient for in-process testing
```

## License

Dual-licensed: MIT OR Apache-2.0. See [`../../LICENSE`](../../LICENSE) for the
project-wide license texts.
