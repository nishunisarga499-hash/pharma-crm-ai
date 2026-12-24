import { useState, useEffect, useCallback } from 'react'
import { useDispatch } from 'react-redux'
import Header from './components/Header'
import Dashboard from './pages/Dashboard'
import LoginForm from './components/LoginForm'
import {
  getAuthToken,
  getMe,
  logout,
  setAuthToken,
  setUnauthorizedHandler,
} from './services/api'
import { resetInteraction } from './redux/slices/interactionSlice'
import { resetChat } from './redux/slices/chatSlice'

export default function App() {
  const dispatch = useDispatch()
  const [user, setUser] = useState(null)
  const [checking, setChecking] = useState(Boolean(getAuthToken()))

  const resetSession = useCallback(() => {
    setAuthToken(null)
    setUser(null)
    dispatch(resetInteraction())
    dispatch(resetChat())
  }, [dispatch])

  useEffect(() => {
    setUnauthorizedHandler(resetSession)
    return () => setUnauthorizedHandler(null)
  }, [resetSession])

  useEffect(() => {
    if (!getAuthToken()) return
    getMe()
      .then((res) => setUser(res.data))
      .catch(() => {
        resetSession()
      })
      .finally(() => setChecking(false))
  }, [resetSession])

  const handleLogout = async () => {
    try {
      await logout()
    } catch {
      // Clear local session even if token was already invalidated
    }
    resetSession()
  }

  if (checking) {
    return (
      <div className="app-shell">
        <Header />
        <p style={{ padding: 24, textAlign: 'center', color: 'var(--ink-soft)' }}>Loading…</p>
      </div>
    )
  }

  return (
    <div className="app-shell">
      <Header user={user} onLogout={handleLogout} />
      {user ? <Dashboard /> : <LoginForm onAuth={setUser} />}
    </div>
  )
}
