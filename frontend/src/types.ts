// Shared domain types mirroring the FastAPI Pydantic schemas.

export interface HCP {
  id: number
  name: string
  specialty?: string | null
  institution?: string | null
  email?: string | null
  segment?: string | null
  created_at: string
}

export interface Interaction {
  id: number
  hcp_id: number
  interaction_type: string
  channel?: string | null
  interaction_date?: string | null
  interaction_time?: string | null
  attendees?: string | null
  topics_discussed?: string | null
  materials_shared?: string | null
  samples_distributed?: string | null
  outcomes?: string | null
  follow_up_actions?: string | null
  notes?: string | null
  summary?: string | null
  sentiment?: string | null
  products_discussed?: string | null
  key_topics?: string | null
  follow_up_required: boolean
  follow_up_notes?: string | null
  source?: string
  created_at: string
  updated_at: string
}

export interface ToolCall {
  tool: string
  args: Record<string, unknown>
  result?: string
}

export interface FormPatch {
  is_interaction_log?: boolean
  hcp_name?: string | null
  interaction_type?: string
  attendees?: string
  topics_discussed?: string
  materials_shared?: string
  samples_distributed?: string
  sentiment?: string
  outcomes?: string
  follow_up_actions?: string
}

export interface ChatResponse {
  reply: string
  tool_calls: ToolCall[]
  llm_enabled: boolean
  form_patch: FormPatch
  suggested_follow_ups: string[]
}

export interface Health {
  status: string
  llm_enabled: boolean
  model: string
}

export type Sentiment = 'Positive' | 'Neutral' | 'Negative'

export interface FormDraft {
  hcp_name: string
  interaction_type: string
  date: string
  time: string
  attendees: string
  topics_discussed: string
  materials_shared: string
  samples_distributed: string
  sentiment: string
  outcomes: string
  follow_up_actions: string
}

export interface ChatMessageT {
  role: 'user' | 'assistant'
  content: string
  tool_calls: ToolCall[]
}

// Payload accepted by POST /api/interactions
export interface InteractionCreateBody {
  hcp_id?: number
  hcp_name?: string
  interaction_type?: string
  channel?: string
  interaction_date?: string
  interaction_time?: string
  attendees?: string
  topics_discussed?: string
  materials_shared?: string
  samples_distributed?: string
  outcomes?: string
  follow_up_actions?: string
  sentiment?: string
  notes?: string
  source?: string
  enrich?: boolean
}
