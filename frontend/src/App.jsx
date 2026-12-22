import { useState, useEffect } from 'react'
import { useDispatch } from 'react-redux'
import Header from './components/Header'
import Dashboard from './pages/Dashboard'
import LoginForm from './components/LoginForm'
import { getAuthToken, getMe, logout, setAuthToken } from './services/api'
import { clearForm } from './redux/slices/interactionSlice'
import { clearDraft } from './redux/slices/chatSlice'

export default function App() {
  const dispatch = useDispatch()
  const [user, setUser] = useState(null)
  const [checking, setChecking] = useState(Boolean(getAuthToken()))

  useEffect(() => {
    if (!getAuthToken()) return
    getMe()
      .then((res) => setUser(res.data))
      .catch(() => {
        setAuthToken(null)
        setUser(null)
      })
      .finally(() => setChecking(false))
  }, [])

  const handleLogout = async () => {
    try {
      await logout()
    } catch {
      // Clear local session even if token was already invalidated
    }
    setAuthToken(null)
    setUser(null)
    dispatch(clearForm())
    dispatch(clearDraft())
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
