import { useState, useRef, useEffect } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { sendMessage } from '../redux/slices/chatSlice'
import { setActiveInteraction } from '../redux/slices/interactionSlice'
import ExtractedInfoCard from './ExtractedInfoCard'

export default function ChatPanel() {
  const dispatch = useDispatch()
  const { messages, extractedData, status } = useSelector((s) => s.chat)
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
    const action = await dispatch(sendMessage({ message, activeInteractionId }))
    // If the agent just logged/edited/summarized an interaction, keep it "in focus"
    const payload = action.payload
    if (payload?.extracted_data?.id) {
      dispatch(setActiveInteraction(payload.extracted_data))
    }
  }

  return (
    <div className="panel">
      <div className="panel-header">
        <h2>AI Assistant</h2>
        {activeInteraction?.id && (
          <span style={{ fontSize: 12, color: 'var(--ink-soft)' }}>
            In focus: #{activeInteraction.id} — {activeInteraction.hcp_name}
          </span>
        )}
      </div>

      <div className="chat-window" ref={scrollRef}>
        {messages.length === 0 && (
          <div className="msg ai">
            Hi! Tell me about an interaction (e.g. "Met Dr. Sharma today, discussed CardioPlus,
            he liked the clinical trial data, shared a brochure, wants another meeting next Tuesday")
            and I'll log it. You can also ask me to edit, search, suggest follow-ups, check compliance,
            or generate an executive summary.
          </div>
        )}
        {messages.map((m, i) => (
          <div key={i} className={`msg ${m.role === 'user' ? 'user' : 'ai'}`}>
            {m.content}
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
