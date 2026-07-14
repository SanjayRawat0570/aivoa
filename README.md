# AI-First CRM — HCP Module · Log Interaction Screen

An AI-first CRM module for pharmaceutical **field sales representatives** to log
their interactions with **Healthcare Professionals (HCPs)**. The **Log
Interaction** screen offers two ways to capture an interaction:

1. **Structured Form** — classic fields (type, channel, notes) where the LLM
   auto-enriches the notes into a summary, sentiment, products discussed, key
   topics and follow-up flags.
2. **Conversational Chat** — a **LangGraph** agent ("FieldForce AI") that
   understands natural language and calls tools to log, edit, retrieve and act
   on interactions.

| Layer | Tech |
|-------|------|
| Frontend | **React 18 + TypeScript + Redux Toolkit** (Vite), Google **Inter** font |
| Backend | **Python + FastAPI** |
| AI Agent | **LangGraph** ReAct agent (5 tools) |
| LLM | **Groq** — `llama-3.3-70b-versatile` (see note below) |
| Database | **Postgres** (Supabase) via SQLAlchemy — MySQL/Postgres compatible |

---

## Architecture

```
frontend (React/Redux, :5173)
      │  REST + /api/chat
      ▼
FastAPI (:8000)
 ├── routers/            REST for form path (interactions, hcps)
 ├── routers/chat.py     drives the LangGraph agent (chat path)
 ├── services.py         shared business logic (used by BOTH REST and tools)
 ├── llm.py              Groq client + LLM enrichment pipeline
 ├── agent/
 │    ├── graph.py       LangGraph ReAct agent (Groq + tools)
 │    └── tools.py       the 5 sales tools
 └── models.py           HCP · Interaction · FollowUp (SQLAlchemy)
```

Both entry points (form and chat) funnel through the same `services.py`, so
data created by the agent and by the form are identical and interchangeable.

> **⚠️ Note on the model:** The assignment mandated Groq's `gemma2-9b-it`.
> Groq has since **decommissioned** that model (the API now returns
> `400 model_decommissioned`). The project therefore uses
> **`llama-3.3-70b-versatile`** — the alternative model the assignment itself
> explicitly names — which is live and better at tool-calling. The model is
> configurable via `GROQ_MODEL` in `.env`, so it switches back the moment Groq
> re-lists a Gemma model.

---

## The LangGraph Agent & its Tools

**Role of the agent:** The agent is the conversational brain of the Log
Interaction screen. It interprets a rep's free-text message, decides which tool
to invoke, executes it against the live database, and replies in plain language
— confirming what it did. This lets a rep log a whole interaction, get it
LLM-enriched, and schedule a follow-up in a single sentence.

It is implemented as a **LangGraph ReAct agent** (`create_react_agent`) bound to
`ChatGroq(gemma2-9b-it)` with the five tools below. The graph loops
`agent → tools → agent` until the model produces a final answer.

### The 5 tools (`backend/app/agent/tools.py`)

| # | Tool | Purpose |
|---|------|---------|
| 1 | **`log_interaction`** *(required)* | Logs a NEW interaction. Runs the **LLM enrichment pipeline** over the rep's notes to extract a **summary**, **sentiment**, **products discussed**, **key topics** and **follow-up** flags — entity extraction + summarization in one call. |
| 2 | **`edit_interaction`** *(required)* | Modifies an EXISTING logged interaction by id (type, channel, notes, summary, sentiment). Optional `re_enrich=True` re-runs the LLM on edited notes. |
| 3 | **`get_interaction_history`** | Retrieves recent interactions for an HCP so a rep can prep for a call. |
| 4 | **`schedule_follow_up`** | Creates a follow-up task/reminder with natural-language dates ("tomorrow", "next week", "2026-08-01"). |
| 5 | **`get_hcp_profile`** | Returns an HCP snapshot (specialty, institution, segment, interaction count, latest sentiment, open follow-ups) plus a **suggested next-best-action**. |

---

## Running the project

### 0. Prerequisites
- Python 3.10+
- Node 18+
- A **Groq API key** — create a free one at <https://console.groq.com/keys>

### 1. Backend

```bash
cd backend
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

pip install -r requirements.txt

cp .env.example .env        # then edit .env and paste your GROQ_API_KEY
uvicorn app.main:app --reload --port 8000
```

Backend runs at <http://localhost:8000> · interactive docs at `/docs`.

> **Database:** Runs on **Supabase Postgres** (satisfies the MySQL/Postgres
> requirement). Set `DATABASE_URL` in `.env` to your Supabase **Session pooler**
> URI (Connect → URI → Session pooler) — newer projects use an
> `aws-1-<region>.pooler.supabase.com` host. Tables auto-create on startup and
> three sample HCPs are seeded. Any Postgres/MySQL URL also works.
>
> *Note:* Supabase's **direct** connection (`db.<ref>.supabase.co:5432`) is
> IPv6-only and won't resolve on most local machines — always use the
> **Session pooler** string.

> **No key?** The app still runs: the form path uses a deterministic offline
> enrichment fallback, and the chat clearly tells you to add a key. Add the key
> to unlock the full LangGraph agent.

### 2. Frontend (React + TypeScript)

```bash
cd frontend
npm install
npm run dev          # start dev server
# npm run typecheck  # tsc --noEmit type check
# npm run build      # typecheck + production build
```

Open <http://localhost:5173>. Vite proxies `/api` → `http://localhost:8000`.

Frontend structure (all TypeScript):
`src/types.ts` (shared domain types) · `src/api.ts` (typed client) ·
`src/store/*` (Redux Toolkit slices + typed hooks) ·
`src/components/*` (InteractionForm, AssistantChat, InteractionList).

---

## Using the screen

- **Left panel** — pick an HCP (or add one) and see open follow-ups.
- **Center** — toggle **Structured Form** ⇄ **Conversational Chat**.
- **Right panel** — live interaction timeline with inline **Edit / Delete**.

**Try in chat (each exercises a tool):**
1. *"Met Dr. Rao, discussed CardioX efficacy, she was very interested — remind me to send the trial data next week"* → `log_interaction` + `schedule_follow_up`
2. *"Show me Dr. Rao's recent interaction history"* → `get_interaction_history`
3. *"What's Dr. Menon's profile and next best action?"* → `get_hcp_profile`
4. *"Edit interaction 1 — change the type to Call"* → `edit_interaction`

Each assistant reply shows expandable **🔧 tool call** chips with the args and
raw result, so you can see the agent's tool use during the demo.

---

## API summary

| Method | Path | Purpose |
|--------|------|---------|
| GET | `/api/health` | status + whether LLM is enabled |
| GET/POST | `/api/hcps` | list / create HCPs |
| GET | `/api/hcps/{id}/interactions` | interaction history |
| GET | `/api/hcps/{id}/followups` | follow-ups |
| GET/POST | `/api/interactions` | list / create (form path, with enrichment) |
| PATCH/DELETE | `/api/interactions/{id}` | edit / delete |
| POST | `/api/chat` | drive the LangGraph agent |
