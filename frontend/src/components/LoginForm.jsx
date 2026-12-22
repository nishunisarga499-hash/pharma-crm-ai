import { useState } from 'react'
import { login, register, setAuthToken } from '../services/api'

export default function LoginForm({ onAuth }) {
  const [mode, setMode] = useState('login')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const fn = mode === 'login' ? login : register
      const res = await fn(username.trim(), password)
      setAuthToken(res.data.token)
      onAuth(res.data.user)
    } catch (err) {
      setError(err?.response?.data?.detail || 'Authentication failed. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ maxWidth: 380, margin: '80px auto', padding: 24 }}>
      <div className="panel" style={{ padding: 24 }}>
        <h2 style={{ marginBottom: 4 }}>
          {mode === 'login' ? 'Sign in' : 'Create rep account'}
        </h2>
        <p style={{ fontSize: 13, color: 'var(--ink-soft)', marginBottom: 16 }}>
          Each sales rep sees only their own logged interactions.
        </p>

        <form onSubmit={handleSubmit} style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
          <div className="field">
            <label>Username</label>
            <input
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="rep_alex"
              minLength={3}
              required
              autoFocus
            />
          </div>

          <div className="field">
            <label>Password</label>
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Minimum 6 characters"
              minLength={6}
              required
            />
          </div>

          {error && (
            <div style={{ fontSize: 13, color: '#b91c1c' }}>{error}</div>
          )}

          <button type="submit" className="btn-primary" disabled={loading}>
            {loading ? 'Please wait…' : mode === 'login' ? 'Sign in' : 'Create account'}
          </button>
        </form>

        <div style={{ marginTop: 14, fontSize: 13, textAlign: 'center' }}>
          {mode === 'login' ? (
            <button
              type="button"
              onClick={() => { setMode('register'); setError('') }}
              style={{ background: 'none', border: 'none', color: 'var(--accent, #0f766e)', cursor: 'pointer' }}
            >
              Need an account? Register
            </button>
          ) : (
            <button
              type="button"
              onClick={() => { setMode('login'); setError('') }}
              style={{ background: 'none', border: 'none', color: 'var(--accent, #0f766e)', cursor: 'pointer' }}
            >
              Already have an account? Sign in
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
