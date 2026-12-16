// Typed client for the regulog-server JSON API (see /docs).

export interface Violation {
  predicate: string
  args: string[]
  message: string
  regulation_ids: string[]
}

export interface DerivationStep {
  derived: string
  rule: string
  substitution: Record<string, string>
  premises?: string[]
  regulation_ids: string[]
}

/** The `regulog.verdict/v1` shape. */
export interface Verdict {
  schema: string
  verdict: 'released' | 'blocked' | 'escalated' | 'refused' | string
  compliant: boolean
  violations: Violation[]
  escalation_required: boolean
  escalation_reasons: string[]
  regulations_cited: string[]
  regulations_considered: string[]
  regulations_retrieved: string[]
  derivation_steps: DerivationStep[]
  audit_trail: string[]
  engines_run: string[]
  engines_consistent: boolean | null
  proof_id: string
  verification_time_ms: number
  profile_defaults?: string[]
}

export interface ClientProfile {
  knowledge_score: number
  liquid_assets: number
  age: number
  risk_tolerance: string
  is_retail: boolean
}

export interface PackSummary {
  id: string
  title: string
  summary: string
  input_label: string
  engines: string[]
  rules_count: number
  rule_pack_sha256: string
  disclaimer: string
}

export interface Regulation {
  id: string
  title?: string
  text: string
  source?: string
  authority?: string
  datalog?: string | null
}

export interface PackDetail extends PackSummary {
  regulations: Regulation[]
}

export interface Scenario {
  id: string
  title: string
  pack_id: string
  text: string
  client_profile: Partial<ClientProfile>
  expect: string
  explain: string
  stale_audit: boolean
  retrieval: 'all' | 'top_k'
  top_k: number
  tags: string[]
}

export interface AdapterSnippet {
  framework: string
  extra: string
  code: string
}

export interface SamplesIndex {
  disclaimer: string
  packs: PackSummary[]
  scenarios: Scenario[]
  adapters: AdapterSnippet[]
  llm_available: boolean
  carveout_available?: boolean
}

export interface RetrievalHit {
  id: string
  title: string
  text: string
  score: number
  matched_terms: string[]
  why: string
}

export interface Retrieval {
  pack_id: string
  query: string
  top_k: number
  method: string
  retrieved: RetrievalHit[]
  not_retrieved: string[]
}

export interface VerifyResponse {
  scenario: Scenario | null
  pack: { id: string; title: string }
  retrieval: Retrieval | null
  result: Verdict
  persisted: boolean
  rule_pack_digests: Record<string, string>
}

export interface ProofSummary {
  proof_id: string
  evaluated_at: string
  kind: string
  rule_pack: string
  verdict: string
  compliant: boolean
  regulations_cited: string[]
  text: string
}

export interface ReplayReport {
  proof_id?: string
  reproduced?: boolean
  digests_match: boolean
  verdict_matches: boolean
  decision_id_matches?: boolean | null
  differences?: string[]
  rule_pack_sha256?: string
}

export interface AdapterRun {
  request_id: string
  request: string
  client_profile: Partial<ClientProfile>
  tool_call: { tool: string; args: Record<string, string> }
  path: string[]
  verdict: string
  violations: string[]
  regulations_cited: string[]
  proof_id: string
  reply: string
}

export interface AdapterResult {
  framework: string
  adapter: string
  graph: string
  agent: string
  rule_pack: string
  runs: AdapterRun[]
  executed: string[]
}

export interface IngestRule {
  rule_id: string
  text: string
  rule_type: string
  section: string
  conditions: string[]
  entities: string[]
  confidence: number | null
  category: string
  datalog_skeleton: string
}

export interface IngestResult {
  source: string
  mode: string
  text: string
  steps: string[]
  rules: IngestRule[]
  llm: { ran: boolean; reason?: string; model?: string; datalog?: string; warning?: string } | null
  note: string
}

/** One provision a carveout rule cites, with its verbatim text. */
export interface CarveoutProvision {
  provision_id: string
  sha256: string
  sha256_verified: boolean
  rule: string
  kind: string
  source: string
  heading?: string | null
  text: string
  source_url?: string | null
  as_of?: string | null
  licence?: string | null
}

export interface CarveoutBlock {
  backend: string
  pack: string
  pack_version: string
  pack_digest: string
  decision_id: string
  verdict: string
  require_approved: boolean
  caveat: string
  facts: {
    supplied: Record<string, unknown>
    extracted: Record<string, { value: unknown; extractor: string; evidence: string }>
    conflicts: unknown[]
    unknown: string[]
    extractors: { name: string; deterministic: boolean; ran: boolean; facts: string[] }[]
    counts: Record<string, number>
  }
}

export interface CarveoutRun {
  one_liner: string
  caveat: string
  pack: string
  text: string
  client_profile: Record<string, unknown>
  require_approved: boolean
  result: Verdict & { carveout: CarveoutBlock }
  decision_id: string
  pack_digest: string
  provisions: CarveoutProvision[]
  quoted: CarveoutProvision[]
  default_mode: { require_approved: boolean; verdict: string; carveout_verdict: string; escalation_reasons: string[] }
  tool_call: { tool: string; args: Record<string, string>; ran: boolean; reply: string | null }
  replay: { reproduced: boolean; decision_id_matches: boolean; record_intact: boolean; digests_match: boolean; differences: string[] }
  proof_id: string
  persisted: boolean
}

export const CARVEOUT_SCENARIO = 'carveout-hero'
export const CARVEOUT_RECORD_KIND = 'regulog.carveout/v1'

async function request<T>(method: string, path: string, body?: unknown): Promise<T> {
  const res = await fetch(path, {
    method,
    headers: body === undefined ? {} : { 'content-type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    const detail = (data as { detail?: unknown }).detail
    const msg = typeof detail === 'string' ? detail : JSON.stringify(detail ?? res.statusText)
    throw new Error(`${res.status}: ${msg}`)
  }
  return data as T
}

const packCache = new Map<string, Promise<PackDetail>>()

export const api = {
  samples: () => request<SamplesIndex>('GET', '/v1/samples'),
  pack: (id: string) => {
    if (!packCache.has(id)) packCache.set(id, request<PackDetail>('GET', `/v1/samples/packs/${encodeURIComponent(id)}`))
    return packCache.get(id)!
  },
  verify: (body: Record<string, unknown>) => request<VerifyResponse>('POST', '/v1/samples/verify', body),
  retrieve: (pack_id: string, query: string, top_k: number) =>
    request<Retrieval>('POST', '/v1/samples/retrieve', { pack_id, query, top_k }),
  proofs: (limit = 50) => request<{ proofs: ProofSummary[] }>('GET', `/v1/proofs?limit=${limit}`),
  proof: (id: string) => request<{ proof_id: string; record: Record<string, unknown> }>('GET', `/v1/proofs/${encodeURIComponent(id)}`),
  replay: (id: string, kind: string) =>
    request<ReplayReport>(
      'POST',
      kind === 'verify' || kind === CARVEOUT_RECORD_KIND ? `/v1/proofs/${encodeURIComponent(id)}/replay` : `/v1/samples/proofs/${encodeURIComponent(id)}/replay`,
    ),
  carveoutRun: (body: { text?: string | null; require_approved?: boolean }) =>
    request<CarveoutRun>('POST', '/v1/samples/carveout-run', body),
  adapterRun: () => request<AdapterResult>('POST', '/v1/samples/adapter-run'),
  ingest: (text: string | null, mode: 'offline' | 'llm') =>
    request<IngestResult>('POST', '/v1/samples/ingest', { text, mode }),
}

export const SAMPLE_RECORD_KIND = 'regulog.sample/v1'
