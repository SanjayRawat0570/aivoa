import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import type { PayloadAction } from '@reduxjs/toolkit'
import { api } from '../api'
import { fetchInteractions } from './interactionSlice'
import type { FormDraft, FormPatch, Interaction, InteractionCreateBody } from '../types'
import type { RootState } from './store'

function today(): string {
  return new Date().toISOString().slice(0, 10)
}
function now(): string {
  return new Date().toTimeString().slice(0, 5)
}

const emptyDraft = (): FormDraft => ({
  hcp_name: '',
  interaction_type: 'Meeting',
  date: today(),
  time: now(),
  attendees: '',
  topics_discussed: '',
  materials_shared: '',
  samples_distributed: '',
  sentiment: 'Neutral',
  outcomes: '',
  follow_up_actions: '',
})

// Persist a form draft (manual "Log" button).
export const saveForm = createAsyncThunk('form/save', async (_: void, { getState, dispatch }) => {
  const d = (getState() as RootState).form.draft
  const body: InteractionCreateBody = {
    hcp_name: d.hcp_name,
    interaction_type: d.interaction_type,
    interaction_date: d.date || undefined,
    interaction_time: d.time || undefined,
    attendees: d.attendees,
    topics_discussed: d.topics_discussed,
    materials_shared: d.materials_shared,
    samples_distributed: d.samples_distributed,
    outcomes: d.outcomes,
    follow_up_actions: d.follow_up_actions,
    sentiment: d.sentiment,
    source: 'form',
    enrich: true,
  }
  const created = await api.createInteraction(body)
  dispatch(fetchInteractions(created.hcp_id))
  return created
})

interface FormState {
  draft: FormDraft
  suggested: string[]
  status: 'idle' | 'saving'
  lastSaved: Interaction | null
  aiFilled: string[]
}

const initialState: FormState = {
  draft: emptyDraft(),
  suggested: [],
  status: 'idle',
  lastSaved: null,
  aiFilled: [],
}

const formSlice = createSlice({
  name: 'form',
  initialState,
  reducers: {
    setField(state, action: PayloadAction<{ field: keyof FormDraft; value: string }>) {
      const { field, value } = action.payload
      state.draft[field] = value
    },
    // Merge AI-extracted fields into the draft (chat -> form auto-fill).
    patchForm(state, action: PayloadAction<FormPatch>) {
      const patch = action.payload || {}
      const filled: string[] = []
      const keys: (keyof FormDraft & keyof FormPatch)[] = [
        'hcp_name',
        'interaction_type',
        'attendees',
        'topics_discussed',
        'materials_shared',
        'samples_distributed',
        'sentiment',
        'outcomes',
        'follow_up_actions',
      ]
      for (const key of keys) {
        const val = patch[key]
        if (val !== undefined && val !== null && val !== '') {
          state.draft[key] = val as string
          filled.push(key)
        }
      }
      state.aiFilled = filled
    },
    setSuggested(state, action: PayloadAction<string[]>) {
      state.suggested = action.payload || []
    },
    applySuggestion(state, action: PayloadAction<string>) {
      const s = action.payload
      state.draft.follow_up_actions = state.draft.follow_up_actions
        ? `${state.draft.follow_up_actions}\n${s}`
        : s
    },
    resetForm(state) {
      state.draft = emptyDraft()
      state.suggested = []
      state.aiFilled = []
      state.lastSaved = null
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(saveForm.pending, (state) => {
        state.status = 'saving'
      })
      .addCase(saveForm.fulfilled, (state, action: PayloadAction<Interaction>) => {
        state.status = 'idle'
        state.lastSaved = action.payload
      })
      .addCase(saveForm.rejected, (state) => {
        state.status = 'idle'
      })
  },
})

export const { setField, patchForm, setSuggested, applySuggestion, resetForm } =
  formSlice.actions
export default formSlice.reducer
