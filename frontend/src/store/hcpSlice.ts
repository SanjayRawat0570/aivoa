import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import type { PayloadAction } from '@reduxjs/toolkit'
import { api } from '../api'
import type { HCP, Health } from '../types'

export const fetchHcps = createAsyncThunk('hcp/fetch', async () => api.listHcps())
export const fetchHealth = createAsyncThunk('hcp/health', async () => api.health())
export const createHcp = createAsyncThunk('hcp/create', async (body: Partial<HCP>) =>
  api.createHcp(body)
)

interface HcpState {
  list: HCP[]
  selectedId: number | null
  status: 'idle' | 'loading'
  health: Health
}

const initialState: HcpState = {
  list: [],
  selectedId: null,
  status: 'idle',
  health: { status: '', llm_enabled: false, model: '' },
}

const hcpSlice = createSlice({
  name: 'hcp',
  initialState,
  reducers: {
    selectHcp(state, action: PayloadAction<number>) {
      state.selectedId = action.payload
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(fetchHcps.pending, (state) => {
        state.status = 'loading'
      })
      .addCase(fetchHcps.fulfilled, (state, action: PayloadAction<HCP[]>) => {
        state.status = 'idle'
        state.list = action.payload
        if (!state.selectedId && action.payload.length) {
          state.selectedId = action.payload[0].id
        }
      })
      .addCase(createHcp.fulfilled, (state, action: PayloadAction<HCP>) => {
        state.list.push(action.payload)
        state.selectedId = action.payload.id
      })
      .addCase(fetchHealth.fulfilled, (state, action: PayloadAction<Health>) => {
        state.health = action.payload
      })
  },
})

export const { selectHcp } = hcpSlice.actions
export default hcpSlice.reducer
