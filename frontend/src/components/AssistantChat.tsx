import { useState, useRef, useEffect } from 'react'
import type { KeyboardEvent } from 'react'
import { useAppDispatch, useAppSelector } from '../store/hooks'
import { sendChat, pushUserMessage } from '../store/chatSlice'

export default function AssistantChat() {
  const dispatch = useAppDispatch()
  const { messages, status } = useAppSelector((s) => s.chat)
  const selectedId = useAppSelector((s) => s.hcp.selectedId)
  const [input, setInput] = useState('')
  const scrollRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    scrollRef.current?.scrollTo(0, scrollRef.current.scrollHeight)
  }, [messages, status])

  function send() {
    const msg = input.trim()
    if (!msg || status === 'loading') return
    dispatch(pushUserMessage(msg))
    dispatch(sendChat({ message: msg, hcpId: selectedId }))
    setInput('')
  }

  return (
    <aside className="panel chat-panel">
      <div className="chat-title">
        <span className="ai-avatar">🤖</span>
        <div>
          <h2>AI Assistant</h2>
          <p>Log interaction via chat</p>
        </div>
      </div>

      <div className="chat-window" ref={scrollRef}>
        {messages.map((m, i) => (
          <div key={i} className={`bubble ${m.role}`}>
            <div className="bubble-content">{m.content}</div>
            {m.tool_calls?.length > 0 && (
              <div className="tool-calls">
                {m.tool_calls.map((tc, j) => (
                  <details key={j} className="tool-call">
                    <summary>🔧 {tc.tool}</summary>
                    <pre>args: {JSON.stringify(tc.args, null, 2)}</pre>
                    {tc.result && <pre className="tool-result">{tc.result}</pre>}
                  </details>
                ))}
              </div>
            )}
          </div>
        ))}
        {status === 'loading' && (
          <div className="bubble assistant">
            <em>Thinking…</em>
          </div>
        )}
      </div>

      <div className="chat-input">
        <input
          placeholder="Describe interaction..."
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e: KeyboardEvent<HTMLInputElement>) => e.key === 'Enter' && send()}
        />
        <button className="log-btn" onClick={send} disabled={status === 'loading'}>
          ⚠ Log
        </button>
      </div>
    </aside>
  )
}
