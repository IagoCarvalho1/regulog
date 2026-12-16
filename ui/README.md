# regulog web UI

The local console served by `regulog ui` (and by `regulog-server` when
`REGULOG_SERVER_UI_ENABLED=true`) at `/ui/`. Vue 3 + TypeScript + Tailwind CSS v4,
built with Vite. No router or state library: one component per page or panel in
`src/components/`, a typed API client in `src/api.ts`, and hash-based page state
in `src/hash.ts`.

Python users never need Node: the build output is committed to
`packages/regulog-server/src/regulog_server/ui/static/`.

## Develop

```bash
# terminal 1: the API on 127.0.0.1:8765
uv run regulog ui --no-browser --port 8765
# terminal 2: the Vite dev server, proxying /v1, /docs and /openapi.json to it
cd ui && npm ci && npm run dev        # http://localhost:5173/ui/
```

## Build

```bash
cd ui && npm run build     # vue-tsc type-check, then vite build into the server package
```

Commit the changed files under `packages/regulog-server/src/regulog_server/ui/static/`.
CI rebuilds and fails if they differ from the sources.

## Deep links

Each page reads its state from the URL hash and runs on load, which is how the
README screenshots are taken with headless Chromium:

| Link | Shows |
| --- | --- |
| `#verify?scenario=promotion-blocked` | a scenario's verdict (any scenario id) |
| `#proofs?open=latest&replay=1` | the newest proof record, replayed |
| `#rules?pack=suitability` | a rule pack with its Datalog |
| `#rules?query=...` | retrieval for a request, and why |
| `#ingest?run=1` | text-to-rules on the bundled excerpt |
| `#adapters?run=1` | the live LangGraph agent run |
| `#api` | links to `/docs` and a curl example |

Render server data with text interpolation only (no `v-html`), and never send a
filesystem path from the browser.
