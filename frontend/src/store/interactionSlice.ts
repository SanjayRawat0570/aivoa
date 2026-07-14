import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import type { PayloadAction } from '@reduxjs/toolkit'
import { api } from '../api'
import type { Interaction } from '../types'

// History panel shows the most recent interactions across all HCPs.
export const fetchRecentInteractions = createAsyncThunk(
  'interactions/fetchRecent',
  async () => api.listAllInteractions()
)

// Kept for compatibility (chat/form dispatch a refresh after mutations).
export const fetchInteractions = createAsyncThunk(
  'interactions/fetch',
  async (_hcpId: number | null | undefined, { dispatch }) => {
    dispatch(fetchRecentInteractions())
    return true
  }
)

export const editInteraction = createAsyncThunk(
  'interactions/edit',
  async (
    { id, changes }: { id: number; changes: Partial<Interaction> },
    { dispatch }
  ) => {
    const updated = await api.updateInteraction(id, changes)
    dispatch(fetchRecentInteractions())
    return updated
  }
)

export const removeInteraction = createAsyncThunk(
  'interactions/remove',
  async ({ id }: { id: number }, { dispatch }) => {
    await api.deleteInteraction(id)
    dispatch(fetchRecentInteractions())
    return id
  }
)

interface InteractionState {
  items: Interaction[]
  status: 'idle' | 'loading'
}

const initialState: InteractionState = { items: [], status: 'idle' }

const interactionSlice = createSlice({
  name: 'interactions',
  initialState,
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(fetchRecentInteractions.pending, (state) => {
        state.status = 'loading'
      })
      .addCase(
        fetchRecentInteractions.fulfilled,
        (state, action: PayloadAction<Interaction[]>) => {
          state.status = 'idle'
          state.items = action.payload
        }
      )
  },
})

export default interactionSlice.reducer
