const sentimentClass = (sentiment) => {
  if (!sentiment) return ''
  const s = sentiment.toLowerCase()
  if (s === 'positive') return 'positive'
  if (s === 'negative') return 'negative'
  return 'neutral'
}

export default function ExtractedInfoCard({ data }) {
  if (!data) return null

  const rows = [
    ['Doctor', data.hcp_name],
    ['Product', (data.products || []).join(', ') || '—'],
    ['Sentiment', data.sentiment],
    ['Materials', (data.materials || []).join(', ') || '—'],
    ['Follow-up', data.followup_required ? (data.followup_date || 'Yes') : 'Not required'],
  ]

  return (
    <div className="extracted-card">
      <h3>Extracted information</h3>
      {rows.map(([label, value]) => (
        <div className="extracted-row" key={label}>
          <span className="k">{label}</span>
          <span className="v">
            {label === 'Sentiment' && value ? (
              <span className={`tag ${sentimentClass(value)}`}>{value}</span>
            ) : (
              value || '—'
            )}
          </span>
        </div>
      ))}
    </div>
  )
}
