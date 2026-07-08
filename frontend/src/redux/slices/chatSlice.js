import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import * as api from '../../services/api'

export const sendMessage = createAsyncThunk(
  'chat/sendMessage',
  async ({ message, activeInteractionId }, { dispatch }) => {
    dispatch(chatSlice.actions.addMessage({ role: 'user', content: message }))
    const response = await api.sendChatMessage(message, activeInteractionId)
    return response.data
  }
)

const initialState = {
  messages: [],       // { role: 'user' | 'ai', content: string }
  extractedData: null,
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
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendMessage.pending, (state) => { state.status = 'loading' })
      .addCase(sendMessage.fulfilled, (state, action) => {
        state.status = 'succeeded'
        state.messages.push({ role: 'ai', content: action.payload.reply })
        state.extractedData = action.payload.extracted_data || null
        state.lastAction = action.payload.action
      })
      .addCase(sendMessage.rejected, (state, action) => {
        state.status = 'failed'
        state.messages.push({ role: 'ai', content: 'Something went wrong. Please try again.' })
      })
  },
})

export const { addMessage } = chatSlice.actions
export default chatSlice.reducer
