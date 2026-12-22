export default function Header({ user, onLogout }) {
  return (
    <header className="app-header" style={{ justifyContent: 'space-between' }}>
      <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
        <div className="mark">Rx</div>
        <div>
          <h1>Pharma CRM Assistant</h1>
          <p>AI-first interaction logging, powered by LangGraph + Groq</p>
        </div>
      </div>
      {user && (
        <div style={{ display: 'flex', alignItems: 'center', gap: 12, fontSize: 13 }}>
          <span style={{ color: 'var(--ink-soft)' }}>Signed in as <strong>{user.username}</strong></span>
          <button
            type="button"
            onClick={onLogout}
            style={{
              padding: '6px 12px',
              borderRadius: 6,
              border: '1px solid var(--border, #d1d5db)',
              background: '#fff',
              cursor: 'pointer',
            }}
          >
            Log out
          </button>
        </div>
      )}
    </header>
  )
}
