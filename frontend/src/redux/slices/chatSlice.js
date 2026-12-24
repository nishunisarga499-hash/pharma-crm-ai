import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import * as api from '../../services/api.js'

export const sendMessage = createAsyncThunk(
  'chat/sendMessage',
  async ({ message, activeInteractionId, draftData }, { dispatch }) => {
    dispatch(chatSlice.actions.addMessage({ role: 'user', content: message }))
    const response = await api.sendChatMessage(message, activeInteractionId, draftData)
    return response.data
  }
)

const initialState = {
  messages: [],       // { role: 'user' | 'ai', content: string, interactions?: array }
  extractedData: null,
  draftData: null,    // incomplete or unsaved draft carried across turns
  lastAction: null,
  status: 'idle',
}

const chatSlice = createSlice({
  name: 'chat',
  initialState,
  reducers: {
    addMessage(state, action) {
      state.messages.push(action.payload)
    },
    setDraftData(state, action) {
      state.draftData = action.payload
    },
    clearDraft(state) {
      state.draftData = null
      state.extractedData = null
    },
    resetChat() {
      return initialState
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendMessage.pending, (state) => { state.status = 'loading' })
      .addCase(sendMessage.fulfilled, (state, action) => {
        state.status = 'succeeded'
        const payload = action.payload
        const interactions =
          payload.action === 'search_interaction' && Array.isArray(payload.result?.interactions)
            ? payload.result.interactions
            : null
        state.messages.push({ role: 'ai', content: payload.reply, interactions })
        state.lastAction = payload.action
        if (payload.extracted_data) {
          state.extractedData = payload.extracted_data
          if (payload.action === 'log_interaction' && !payload.extracted_data.id) {
            state.draftData = payload.extracted_data
          } else if (payload.extracted_data.id) {
            state.draftData = null
          }
        }
      })
      .addCase(sendMessage.rejected, (state) => {
        state.status = 'failed'
        state.messages.push({ role: 'ai', content: 'Something went wrong. Please try again.' })
      })
  },
})

export const { addMessage, setDraftData, clearDraft, resetChat } = chatSlice.actions
export default chatSlice.reducer
