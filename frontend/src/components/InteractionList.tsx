import { useState } from 'react'
import { useAppDispatch, useAppSelector } from '../store/hooks'
import { editInteraction, removeInteraction } from '../store/interactionSlice'
import type { Interaction } from '../types'

const TYPES = ['Meeting', 'Call', 'Visit', 'Email', 'Conference']

interface EditFormProps {
  item: Interaction
  onDone: () => void
}

function EditForm({ item, onDone }: EditFormProps) {
  const dispatch = useAppDispatch()
  const [draft, setDraft] = useState({
    interaction_type: item.interaction_type,
    topics_discussed: item.topics_discussed || item.notes || '',
    sentiment: item.sentiment || 'Neutral',
  })
  function save() {
    dispatch(editInteraction({ id: item.id, changes: draft }))
    onDone()
  }
  return (
    <div className="edit-form">
      <select
        value={draft.interaction_type}
        onChange={(e) => setDraft({ ...draft, interaction_type: e.target.value })}
      >
        {TYPES.map((t) => (
          <option key={t}>{t}</option>
        ))}
      </select>
      <textarea
        rows={2}
        value={draft.topics_discussed}
        onChange={(e) => setDraft({ ...draft, topics_discussed: e.target.value })}
      />
      <select
        value={draft.sentiment}
        onChange={(e) => setDraft({ ...draft, sentiment: e.target.value })}
      >
        {['Positive', 'Neutral', 'Negative'].map((s) => (
          <option key={s}>{s}</option>
        ))}
      </select>
      <div className="row">
        <button className="primary small" onClick={save}>Save</button>
        <button className="mini" onClick={onDone}>Cancel</button>
      </div>
    </div>
  )
}

export default function InteractionList() {
  const dispatch = useAppDispatch()
  const items = useAppSelector((s) => s.interactions.items)
  const hcps = useAppSelector((s) => s.hcp.list)
  const [editingId, setEditingId] = useState<number | null>(null)
  const nameFor = (id: number) => hcps.find((h) => h.id === id)?.name || `HCP #${id}`

  return (
    <section className="panel history-panel">
      <div className="panel-head">
        <h2 className="panel-title">Recent Interactions</h2>
        <span className="count">{items.length}</span>
      </div>

      {items.length === 0 && <p className="muted">No interactions logged yet.</p>}

      <div className="timeline-grid">
        {items.map((it) => (
          <div key={it.id} className="timeline-item">
            <div className="ti-head">
              <span className="ti-hcp">{nameFor(it.hcp_id)}</span>
              <span className="ti-type">{it.interaction_type}</span>
              <span className={`sentiment ${(it.sentiment || '').toLowerCase()}`}>
                {it.sentiment}
              </span>
              <span className={`src src-${it.source}`}>{it.source}</span>
              <span className="ti-date">
                {it.interaction_date
                  ? new Date(it.interaction_date).toLocaleDateString()
                  : ''}
              </span>
            </div>

            {editingId === it.id ? (
              <EditForm item={it} onDone={() => setEditingId(null)} />
            ) : (
              <>
                <p className="ti-summary">
                  {it.topics_discussed || it.summary || it.notes}
                </p>
                {it.materials_shared && (
                  <p className="ti-meta"><b>Materials:</b> {it.materials_shared}</p>
                )}
                {it.products_discussed && (
                  <p className="ti-meta"><b>Products:</b> {it.products_discussed}</p>
                )}
                {it.follow_up_actions && (
                  <p className="ti-followup">↪ {it.follow_up_actions}</p>
                )}
                <div className="ti-actions">
                  <button className="mini" onClick={() => setEditingId(it.id)}>Edit</button>
                  <button
                    className="mini danger"
                    onClick={() => dispatch(removeInteraction({ id: it.id }))}
                  >
                    Delete
                  </button>
                </div>
              </>
            )}
          </div>
        ))}
      </div>
    </section>
  )
}
