import { useState, useEffect } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { submitInteraction, clearForm } from '../redux/slices/interactionSlice'
import { clearDraft, setDraftData } from '../redux/slices/chatSlice'

const emptyForm = {
  hcp_name: '',
  specialty: '',
  hospital: '',
  date: '',
  interaction_type: 'In-person',
  topics: '',
  products: '',
  sentiment: 'Neutral',
  materials: '',
  followup_required: false,
  followup_date: '',
  notes: '',
}

const toFormState = (data) => ({
  hcp_name: data.hcp_name || '',
  specialty: data.specialty || '',
  hospital: data.hospital || '',
  date: data.date || '',
  interaction_type: data.interaction_type || 'In-person',
  topics: Array.isArray(data.topics) ? data.topics.join(', ') : '',
  products: Array.isArray(data.products) ? data.products.join(', ') : '',
  sentiment: data.sentiment || 'Neutral',
  materials: Array.isArray(data.materials) ? data.materials.join(', ') : '',
  followup_required: Boolean(data.followup_required),
  followup_date: data.followup_date || '',
  notes: data.notes || '',
})

const toPayload = (form) => ({
  hcp_name: form.hcp_name.trim(),
  specialty: form.specialty.trim() || null,
  hospital: form.hospital.trim() || null,
  date: form.date.trim() || null,
  interaction_type: form.interaction_type || null,
  topics: form.topics ? form.topics.split(',').map((t) => t.trim()).filter(Boolean) : [],
  products: form.products ? form.products.split(',').map((t) => t.trim()).filter(Boolean) : [],
  materials: form.materials ? form.materials.split(',').map((t) => t.trim()).filter(Boolean) : [],
  sentiment: form.sentiment || null,
  followup_required: form.followup_required,
  followup_date: form.followup_required ? (form.followup_date.trim() || null) : null,
  notes: form.notes.trim() || null,
})

export default function InteractionForm() {
  const dispatch = useDispatch()
  const extractedData = useSelector((s) => s.chat.extractedData)
  const activeInteraction = useSelector((s) => s.interaction.activeInteraction)
  const status = useSelector((s) => s.interaction.status)
  const error = useSelector((s) => s.interaction.error)
  const [form, setForm] = useState(emptyForm)
  const [recordId, setRecordId] = useState(null)

  useEffect(() => {
    if (!extractedData) return
    setForm(toFormState(extractedData))
    // A new chat draft has no id, so never keep the previous record's id linked
    setRecordId(extractedData.id || null)
  }, [extractedData])

  useEffect(() => {
    if (!activeInteraction) return
    setForm(toFormState(activeInteraction))
    setRecordId(activeInteraction.id || null)
  }, [activeInteraction])

  const update = (field) => (e) => {
    const value = e.target.type === 'checkbox' ? e.target.checked : e.target.value
    const next = { ...form, [field]: value }
    setForm(next)
    // Sync manual edits on an unsaved draft into Redux so the next chat message preserves them
    if (!recordId) {
      dispatch(setDraftData(toPayload(next)))
    }
  }

  const handleClear = () => {
    setForm(emptyForm)
    setRecordId(null)
    dispatch(clearForm())
    dispatch(clearDraft())
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    const payload = toPayload(form)
    const result = await dispatch(submitInteraction({ id: recordId, data: payload }))
    if (submitInteraction.fulfilled.match(result)) {
      dispatch(clearDraft())
    }
  }

  return (
    <form onSubmit={handleSubmit}>
      <div className="form-grid">
        <div className="field full">
          <label>HCP Name</label>
          <input value={form.hcp_name} onChange={update('hcp_name')} placeholder="Dr. Sharma" required />
        </div>

        <div className="field">
          <label>Specialty</label>
          <input value={form.specialty} onChange={update('specialty')} placeholder="Cardiology" />
        </div>

        <div className="field">
          <label>Hospital / Clinic</label>
          <input value={form.hospital} onChange={update('hospital')} placeholder="City General" />
        </div>

        <div className="field">
          <label>Date</label>
          <input type="date" value={form.date} onChange={update('date')} required />
        </div>

        <div className="field">
          <label>Interaction Type</label>
          <select value={form.interaction_type} onChange={update('interaction_type')}>
            <option>In-person</option>
            <option>Video call</option>
            <option>Phone call</option>
            <option>Conference</option>
          </select>
        </div>

        <div className="field full">
          <label>Discussion Topics (comma separated)</label>
          <input value={form.topics} onChange={update('topics')} placeholder="Clinical trial data, dosing" />
        </div>

        <div className="field full">
          <label>Products Discussed (comma separated)</label>
          <input value={form.products} onChange={update('products')} placeholder="CardioPlus" required />
        </div>

        <div className="field">
          <label>Sentiment</label>
          <select value={form.sentiment} onChange={update('sentiment')}>
            <option>Positive</option>
            <option>Neutral</option>
            <option>Negative</option>
          </select>
        </div>

        <div className="field">
          <label>Materials Shared</label>
          <input value={form.materials} onChange={update('materials')} placeholder="Brochure" />
        </div>

        <div className="field">
          <label className="checkbox-field">
            <input type="checkbox" checked={form.followup_required} onChange={update('followup_required')} />
            Follow-up required
          </label>
        </div>

        {form.followup_required && (
          <div className="field">
            <label>Next Follow-up Date</label>
            <input type="date" value={form.followup_date} onChange={update('followup_date')} />
          </div>
        )}

        <div className="field full">
          <label>Additional Notes</label>
          <textarea value={form.notes} onChange={update('notes')} placeholder="Anything else worth logging..." />
        </div>
      </div>

      {status === 'failed' && error && (
        <div
          role="alert"
          style={{
            marginTop: 12,
            padding: '8px 12px',
            borderRadius: 6,
            border: '1px solid #fecaca',
            background: '#fef2f2',
            color: '#b91c1c',
            fontSize: 13,
          }}
        >
          {error}
        </div>
      )}

      <div style={{ marginTop: 16, display: 'flex', gap: 8, alignItems: 'center' }}>
        <button type="submit" className="btn-primary" disabled={status === 'loading'}>
          {status === 'loading'
            ? 'Saving…'
            : recordId
              ? `Update Interaction #${recordId}`
              : 'Save Interaction'}
        </button>
        <button
          type="button"
          onClick={handleClear}
          disabled={status === 'loading'}
          style={{
            padding: '8px 14px',
            borderRadius: 6,
            border: '1px solid var(--border, #d1d5db)',
            background: '#fff',
            cursor: 'pointer',
          }}
        >
          New / Clear
        </button>
      </div>
    </form>
  )
}
