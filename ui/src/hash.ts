// Tiny hash-based page state: "#verify?scenario=promotion-blocked".
import { ref } from 'vue'

export const PAGES = ['verify', 'proofs', 'rules', 'ingest', 'adapters', 'api'] as const
export type Page = (typeof PAGES)[number]

export interface Route {
  page: Page
  params: URLSearchParams
}

function parse(): Route {
  const raw = window.location.hash.replace(/^#/, '')
  const [name, query = ''] = raw.split('?', 2)
  const page = (PAGES as readonly string[]).includes(name) ? (name as Page) : 'verify'
  return { page, params: new URLSearchParams(query) }
}

export const route = ref<Route>(parse())

window.addEventListener('hashchange', () => {
  route.value = parse()
})

export function go(page: Page, params: Record<string, string> = {}): void {
  const q = new URLSearchParams(params).toString()
  window.location.hash = q ? `${page}?${q}` : page
}
