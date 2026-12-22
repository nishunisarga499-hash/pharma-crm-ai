import { useState, useRef, useEffect } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { sendMessage, clearDraft } from '../redux/slices/chatSlice'
import { setActiveInteraction } from '../redux/slices/interactionSlice'
import ExtractedInfoCard from './ExtractedInfoCard'

export default function ChatPanel() {
  const dispatch = useDispatch()
  const { messages, extractedData, draftData, status } = useSelector((s) => s.chat)
  const activeInteraction = useSelector((s) => s.interaction.activeInteraction)
  const [input, setInput] = useState('')
  const scrollRef = useRef(null)

  useEffect(() => {
    scrollRef.current?.scrollTo({ top: scrollRef.current.scrollHeight, behavior: 'smooth' })
  }, [messages])

  const handleSend = async (e) => {
    e.preventDefault()
    if (!input.trim()) return
    const message = input
    setInput('')
    const activeInteractionId = activeInteraction?.id || null
    const action = await dispatch(sendMessage({ message, activeInteractionId, draftData }))
    const payload = action.payload
    if (payload?.action === 'log_interaction' && payload?.extracted_data && !payload.extracted_data.id) {
      // A new chat draft must not stay linked to the previously selected record
      dispatch(setActiveInteraction(null))
    } else if (payload?.extracted_data?.id) {
      dispatch(setActiveInteraction(payload.extracted_data))
      dispatch(clearDraft())
    }
  }

  const handleSelectResult = (item) => {
    dispatch(clearDraft())
    dispatch(setActiveInteraction(item))
  }

  return (
    <div className="panel">
      <div className="panel-header">
        <h2>AI Assistant</h2>
        {activeInteraction?.id ? (
          <span style={{ fontSize: 12, color: 'var(--ink-soft)' }}>
            In focus: #{activeInteraction.id} — {activeInteraction.hcp_name}
          </span>
        ) : draftData ? (
          <span style={{ fontSize: 12, color: 'var(--ink-soft)' }}>
            Draft in progress (not saved yet)
          </span>
        ) : null}
      </div>

      <div className="chat-window" ref={scrollRef}>
        {messages.length === 0 && (
          <div className="msg ai">
            Hi! Tell me about an interaction (e.g. "Met Dr. Sharma today, discussed CardioPlus,
            he liked the clinical trial data, shared a brochure, wants another meeting next Tuesday")
            and I'll fill in the form for you to review and save. You can also ask me to edit,
            search, suggest follow-ups, check required fields, or generate an executive summary.
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`msg ${m.role === 'user' ? 'user' : 'ai'}`} style={{ whiteSpace: 'pre-line' }}>
            {m.content}
            {m.interactions && m.interactions.length > 0 && (
              <div style={{ marginTop: 8, display: 'flex', flexDirection: 'column', gap: 4 }}>
                {m.interactions.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => handleSelectResult(item)}
                    style={{
                      textAlign: 'left',
                      fontSize: 12,
                      padding: '6px 8px',
                      borderRadius: 6,
                      border: '1px solid var(--border, #d1d5db)',
                      background: '#fff',
                      cursor: 'pointer',
                    }}
                  >
                    Open #{item.id} — {item.hcp_name || 'Unknown HCP'} ({item.date || 'No date'})
                  </button>
                ))}
              </div>
            )}
          </div>
        ))}
        {status === 'loading' && <div className="msg ai">Thinking…</div>}
      </div>

      {extractedData && <ExtractedInfoCard data={extractedData} />}

      <form className="chat-input-row" onSubmit={handleSend}>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Describe an interaction, or ask me to edit/search/summarize…"
        />
        <button type="submit" className="btn-primary" disabled={status === 'loading'}>
          Send
        </button>
      </form>
    </div>
  )
}
