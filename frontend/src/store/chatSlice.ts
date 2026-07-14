import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import type { PayloadAction } from '@reduxjs/toolkit'
import { api } from '../api'
import { fetchInteractions } from './interactionSlice'
import { patchForm, setSuggested } from './formSlice'
import { fetchHcps } from './hcpSlice'
import type { ChatMessageT, ChatResponse } from '../types'
import type { RootState } from './store'

export const sendChat = createAsyncThunk(
  'chat/send',
  async (
    { message, hcpId }: { message: string; hcpId: number | null },
    { getState, dispatch }
  ) => {
    const state = getState() as RootState
    const history = state.chat.messages.map((m) => ({
      role: m.role,
      content: m.content,
    }))
    const res: ChatResponse = await api.chat({ message, hcp_id: hcpId, history })

    // Auto-fill the left-hand form from the AI's extracted fields.
    if (res.form_patch && Object.keys(res.form_patch).length) {
      dispatch(patchForm(res.form_patch))
    }
    if (res.suggested_follow_ups) dispatch(setSuggested(res.suggested_follow_ups))

    // A tool may have created/updated data — refresh HCPs and interactions.
    dispatch(fetchHcps())
    if (hcpId) dispatch(fetchInteractions(hcpId))
    return res
  }
)

interface ChatState {
  messages: ChatMessageT[]
  status: 'idle' | 'loading'
}

const initialState: ChatState = {
  messages: [
    {
      role: 'assistant',
      content:
        'Log interaction details here (e.g., "Met Dr. Smith, discussed Product X efficacy, positive sentiment, shared brochure") or ask for help.',
      tool_calls: [],
    },
  ],
  status: 'idle',
}

const chatSlice = createSlice({
  name: 'chat',
  initialState,
  reducers: {
    pushUserMessage(state, action: PayloadAction<string>) {
      state.messages.push({ role: 'user', content: action.payload, tool_calls: [] })
    },
    resetChat(state) {
      state.messages = state.messages.slice(0, 1)
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendChat.pending, (state) => {
        state.status = 'loading'
      })
      .addCase(sendChat.fulfilled, (state, action: PayloadAction<ChatResponse>) => {
        state.status = 'idle'
        state.messages.push({
          role: 'assistant',
          content: action.payload.reply,
          tool_calls: action.payload.tool_calls || [],
        })
      })
      .addCase(sendChat.rejected, (state, action) => {
        state.status = 'idle'
        state.messages.push({
          role: 'assistant',
          content: `⚠️ Error: ${action.error.message}`,
          tool_calls: [],
        })
      })
  },
})

export const { pushUserMessage, resetChat } = chatSlice.actions
export default chatSlice.reducer
