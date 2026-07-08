import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
})

export const createInteraction = (payload) => api.post('/interaction', payload)
export const getInteraction = (id) => api.get(`/interaction/${id}`)
export const updateInteraction = (id, payload) => api.put(`/interaction/${id}`, payload)
export const searchInteractions = (params) => api.get('/search', { params })
export const sendChatMessage = (message, activeInteractionId) =>
  api.post('/chat', { message, active_interaction_id: activeInteractionId })

export default api
