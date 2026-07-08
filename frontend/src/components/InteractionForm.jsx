import { useState } from 'react'
import { useDispatch, useSelector } from 'react-redux'
import { submitInteraction } from '../redux/slices/interactionSlice'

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

export default function InteractionForm() {
  const dispatch = useDispatch()
  const status = useSelector((s) => s.interaction.status)
  const [form, setForm] = useState(emptyForm)

  const update = (field) => (e) => {
    const value = e.target.type === 'checkbox' ? e.target.checked : e.target.value
    setForm((f) => ({ ...f, [field]: value }))
  }

  const handleSubmit = (e) => {
    e.preventDefault()
    const payload = {
      ...form,
      topics: form.topics ? form.topics.split(',').map((t) => t.trim()).filter(Boolean) : [],
      products: form.products ? form.products.split(',').map((t) => t.trim()).filter(Boolean) : [],
      materials: form.materials ? form.materials.split(',').map((t) => t.trim()).filter(Boolean) : [],
    }
    dispatch(submitInteraction(payload))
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

      <div style={{ marginTop: 16 }}>
        <button type="submit" className="btn-primary" disabled={status === 'loading'}>
          {status === 'loading' ? 'Saving…' : 'Save Interaction'}
        </button>
      </div>
    </form>
  )
}
