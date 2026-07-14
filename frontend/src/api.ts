// Thin, typed API client for the FastAPI backend.
import type {
  ChatResponse,
  HCP,
  Health,
  Interaction,
  InteractionCreateBody,
} from './types'

const BASE = import.meta.env.VITE_API_BASE || ''

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const res = await fetch(`${BASE}${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
  })
  if (!res.ok) {
    const text = await res.text()
    throw new Error(text || `Request failed: ${res.status}`)
  }
  if (res.status === 204) return undefined as T
  return res.json() as Promise<T>
}

export interface ChatBody {
  message: string
  hcp_id?: number | null
  history: { role: string; content: string }[]
}

export const api = {
  health: () => request<Health>('/api/health'),
  listHcps: () => request<HCP[]>('/api/hcps'),
  createHcp: (body: Partial<HCP>) =>
    request<HCP>('/api/hcps', { method: 'POST', body: JSON.stringify(body) }),
  listInteractions: (hcpId: number) =>
    request<Interaction[]>(`/api/hcps/${hcpId}/interactions`),
  listAllInteractions: () => request<Interaction[]>('/api/interactions'),
  createInteraction: (body: InteractionCreateBody) =>
    request<Interaction>('/api/interactions', {
      method: 'POST',
      body: JSON.stringify(body),
    }),
  updateInteraction: (id: number, body: Partial<Interaction>) =>
    request<Interaction>(`/api/interactions/${id}`, {
      method: 'PATCH',
      body: JSON.stringify(body),
    }),
  deleteInteraction: (id: number) =>
    request<void>(`/api/interactions/${id}`, { method: 'DELETE' }),
  chat: (body: ChatBody) =>
    request<ChatResponse>('/api/chat', { method: 'POST', body: JSON.stringify(body) }),
}
