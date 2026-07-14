import type { ChangeEvent, FormEvent } from 'react'
import { useAppDispatch, useAppSelector } from '../store/hooks'
import { setField, saveForm, applySuggestion, resetForm } from '../store/formSlice'
import type { FormDraft } from '../types'

const TYPES = ['Meeting', 'Call', 'Visit', 'Email', 'Conference']
const SENTIMENTS: { key: string; emoji: string }[] = [
  { key: 'Positive', emoji: '😊' },
  { key: 'Neutral', emoji: '😐' },
  { key: 'Negative', emoji: '🙁' },
]

export default function InteractionForm() {
  const dispatch = useAppDispatch()
  const { draft, suggested, aiFilled, status, lastSaved } = useAppSelector((s) => s.form)

  const set =
    (field: keyof FormDraft) =>
    (e: ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) =>
      dispatch(setField({ field, value: e.target.value }))
  const filled = (f: keyof FormDraft) => (aiFilled.includes(f) ? 'ai-filled' : '')

  function submit(e: FormEvent) {
    e.preventDefault()
    if (!draft.hcp_name.trim()) return
    dispatch(saveForm())
  }

  return (
    <section className="panel form-panel">
      <h2 className="panel-title">Interaction Details</h2>

      <form onSubmit={submit} className="log-form">
        <div className="grid-2">
          <label>
            HCP Name
            <input
              className={filled('hcp_name')}
              placeholder="Search or select HCP..."
              value={draft.hcp_name}
              onChange={set('hcp_name')}
            />
          </label>
          <label>
            Interaction Type
            <select
              className={filled('interaction_type')}
              value={draft.interaction_type}
              onChange={set('interaction_type')}
            >
              {TYPES.map((t) => (
                <option key={t}>{t}</option>
              ))}
            </select>
          </label>
        </div>

        <div className="grid-2">
          <label>
            Date
            <input type="date" value={draft.date} onChange={set('date')} />
          </label>
          <label>
            Time
            <input type="time" value={draft.time} onChange={set('time')} />
          </label>
        </div>

        <label>
          Attendees
          <input
            className={filled('attendees')}
            placeholder="Enter names or search..."
            value={draft.attendees}
            onChange={set('attendees')}
          />
        </label>

        <label>
          Topics Discussed
          <textarea
            className={filled('topics_discussed')}
            rows={3}
            placeholder="Enter key discussion points..."
            value={draft.topics_discussed}
            onChange={set('topics_discussed')}
          />
        </label>
        <button type="button" className="ghost-btn" disabled>
          ✨ Summarize from Voice Note (Requires Consent)
        </button>

        <div className="section-label">Materials Shared / Samples Distributed</div>
        <div className="subcard">
          <div className="subcard-head">
            <span>Materials Shared</span>
            <button type="button" className="mini">🔍 Search/Add</button>
          </div>
          <input
            className={`bare ${filled('materials_shared')}`}
            placeholder="No materials added."
            value={draft.materials_shared}
            onChange={set('materials_shared')}
          />
        </div>
        <div className="subcard">
          <div className="subcard-head">
            <span>Samples Distributed</span>
            <button type="button" className="mini">＋ Add Sample</button>
          </div>
          <input
            className={`bare ${filled('samples_distributed')}`}
            placeholder="No samples added."
            value={draft.samples_distributed}
            onChange={set('samples_distributed')}
          />
        </div>

        <div className="section-label">Observed/Inferred HCP Sentiment</div>
        <div className={`sentiment-row ${filled('sentiment')}`}>
          {SENTIMENTS.map((s) => (
            <label key={s.key} className="radio">
              <input
                type="radio"
                name="sentiment"
                checked={draft.sentiment === s.key}
                onChange={() => dispatch(setField({ field: 'sentiment', value: s.key }))}
              />
              <span className="emoji">{s.emoji}</span> {s.key}
            </label>
          ))}
        </div>

        <label>
          Outcomes
          <textarea
            className={filled('outcomes')}
            rows={2}
            placeholder="Key outcomes or agreements..."
            value={draft.outcomes}
            onChange={set('outcomes')}
          />
        </label>

        <label>
          Follow-up Actions
          <textarea
            className={filled('follow_up_actions')}
            rows={2}
            placeholder="Enter next steps or tasks..."
            value={draft.follow_up_actions}
            onChange={set('follow_up_actions')}
          />
        </label>

        {suggested.length > 0 && (
          <div className="ai-suggestions">
            <span className="ai-sugg-label">AI Suggested Follow-ups:</span>
            {suggested.map((s, i) => (
              <button
                type="button"
                key={i}
                className="sugg-link"
                onClick={() => dispatch(applySuggestion(s))}
              >
                + {s}
              </button>
            ))}
          </div>
        )}

        <div className="form-actions">
          <button className="primary" disabled={status === 'saving' || !draft.hcp_name.trim()}>
            {status === 'saving' ? 'Logging…' : 'Log Interaction'}
          </button>
          <button type="button" className="mini" onClick={() => dispatch(resetForm())}>
            Clear
          </button>
          {lastSaved && <span className="saved-ok">✓ Saved #{lastSaved.id}</span>}
        </div>
      </form>
    </section>
  )
}
