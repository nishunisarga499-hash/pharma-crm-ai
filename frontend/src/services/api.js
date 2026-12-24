import axios from 'axios'

const TOKEN_KEY = 'pharma_crm_token'

const api = axios.create({
  baseURL: '/api',
  headers: { 'Content-Type': 'application/json' },
})

let onUnauthorized = null

export const setUnauthorizedHandler = (handler) => {
  onUnauthorized = handler
}

api.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY)
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    const status = error?.response?.status
    const url = error?.config?.url || ''
    const isAuthAttempt = url.includes('/auth/login') || url.includes('/auth/register')
    if (status === 401 && !isAuthAttempt && onUnauthorized) {
      onUnauthorized()
    }
    return Promise.reject(error)
  }
)

export const setAuthToken = (token) => {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token)
  } else {
    localStorage.removeItem(TOKEN_KEY)
  }
}

export const getAuthToken = () => localStorage.getItem(TOKEN_KEY)

export const register = (username, password) =>
  api.post('/auth/register', { username, password })
export const login = (username, password) =>
  api.post('/auth/login', { username, password })
export const logout = () => api.post('/auth/logout')
export const getMe = () => api.get('/auth/me')

export const createInteraction = (payload) => api.post('/interaction', payload)
export const getInteraction = (id) => api.get(`/interaction/${id}`)
export const updateInteraction = (id, payload) => api.put(`/interaction/${id}`, payload)
export const searchInteractions = (params) => api.get('/search', { params })
export const sendChatMessage = (message, activeInteractionId, draftData = null) =>
  api.post('/chat', {
    message,
    active_interaction_id: activeInteractionId,
    draft_data: draftData,
  })

export default api
