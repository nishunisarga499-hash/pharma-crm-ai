import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import * as api from '../../services/api.js'

const _extractErrorMessage = (err) => {
  const detail = err?.response?.data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && detail.length > 0) {
    return detail.map((d) => d.msg || JSON.stringify(d)).join('; ')
  }
  return err?.message || 'Failed to save interaction. Please try again.'
}

export const submitInteraction = createAsyncThunk(
  'interaction/submit',
  async ({ id, data }, { rejectWithValue }) => {
    try {
      const response = id
        ? await api.updateInteraction(id, data)
        : await api.createInteraction(data)
      return response.data
    } catch (err) {
      return rejectWithValue(_extractErrorMessage(err))
    }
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
      state.error = null
    },
    resetInteraction() {
      return initialState
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(submitInteraction.pending, (state) => {
        state.status = 'loading'
        state.error = null
      })
      .addCase(submitInteraction.fulfilled, (state, action) => {
        state.status = 'succeeded'
        state.error = null
        state.activeInteraction = action.payload
      })
      .addCase(submitInteraction.rejected, (state, action) => {
        state.status = 'failed'
        state.error = action.payload || action.error.message || 'Failed to save interaction.'
      })
      .addCase(fetchInteraction.fulfilled, (state, action) => {
        state.activeInteraction = action.payload
      })
      .addCase(runSearch.fulfilled, (state, action) => {
        state.searchResults = action.payload.interactions
      })
  },
})

export const { setActiveInteraction, clearForm, resetInteraction } = interactionSlice.actions
export default interactionSlice.reducer
