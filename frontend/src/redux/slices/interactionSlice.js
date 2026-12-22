import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import * as api from '../../services/api'

export const submitInteraction = createAsyncThunk(
  'interaction/submit',
  async ({ id, data }) => {
    const response = id
      ? await api.updateInteraction(id, data)
      : await api.createInteraction(data)
    return response.data
  }
)

export const fetchInteraction = createAsyncThunk(
  'interaction/fetch',
  async (id) => {
    const response = await api.getInteraction(id)
    return response.data
  }
)

export const runSearch = createAsyncThunk(
  'interaction/search',
  async (params) => {
    const response = await api.searchInteractions(params)
    return response.data
  }
)

const initialState = {
  activeInteraction: null,   // the interaction currently "in focus" for chat context
  searchResults: [],
  status: 'idle',            // idle | loading | succeeded | failed
  error: null,
}

const interactionSlice = createSlice({
  name: 'interaction',
  initialState,
  reducers: {
    setActiveInteraction(state, action) {
      state.activeInteraction = action.payload
    },
    clearForm(state) {
      state.activeInteraction = null
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(submitInteraction.pending, (state) => { state.status = 'loading' })
      .addCase(submitInteraction.fulfilled, (state, action) => {
        state.status = 'succeeded'
        state.activeInteraction = action.payload
      })
      .addCase(submitInteraction.rejected, (state, action) => {
        state.status = 'failed'
        state.error = action.error.message
      })
      .addCase(fetchInteraction.fulfilled, (state, action) => {
        state.activeInteraction = action.payload
      })
      .addCase(runSearch.fulfilled, (state, action) => {
        state.searchResults = action.payload.interactions
      })
  },
})

export const { setActiveInteraction, clearForm } = interactionSlice.actions
export default interactionSlice.reducer
