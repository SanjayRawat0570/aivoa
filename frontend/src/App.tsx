import { useEffect } from 'react'
import { useAppDispatch, useAppSelector } from './store/hooks'
import { fetchHcps, fetchHealth } from './store/hcpSlice'
import { fetchRecentInteractions } from './store/interactionSlice'
import InteractionForm from './components/InteractionForm'
import AssistantChat from './components/AssistantChat'
import InteractionList from './components/InteractionList'

export default function App() {
  const dispatch = useAppDispatch()
  const health = useAppSelector((s) => s.hcp.health)

  useEffect(() => {
    dispatch(fetchHcps())
    dispatch(fetchHealth())
    dispatch(fetchRecentInteractions())
  }, [dispatch])

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <span className="logo">◈</span>
          <div>
            <h1>FieldForce CRM</h1>
            <p>HCP Module · Log Interaction</p>
          </div>
        </div>
        <div className={`llm-badge ${health.llm_enabled ? 'on' : 'off'}`}>
          {health.llm_enabled ? `LLM: ${health.model}` : 'LLM: offline (set GROQ_API_KEY)'}
        </div>
      </header>

      <main className="log-screen">
        <h1 className="screen-title">Log HCP Interaction</h1>
        <div className="two-col">
          <InteractionForm />
          <AssistantChat />
        </div>
        <InteractionList />
      </main>
    </div>
  )
}
