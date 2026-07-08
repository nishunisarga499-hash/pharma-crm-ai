# Pharma CRM — AI-first Interaction Logging

An AI-first CRM workflow for pharma sales reps: a structured logging form plus a
conversational assistant, backed by a **LangGraph supervisor agent** with six tools,
running on **Groq** (`llama-3.3-70b-versatile`), **FastAPI**, **PostgreSQL**, and a **React + Redux** frontend.

The LangGraph supervisor agent classifies each user request and dynamically routes it to one of six specialized tools using conditional graph edges, enabling a true AI-first workflow instead of traditional rule-based routing.

The core idea being demonstrated: instead of a rep manually filling in every CRM field,
they can just describe what happened in plain language ("Met Dr. Sharma today, discussed
CardioPlus, he liked the trial data, shared a brochure, wants to meet again Tuesday") and
an agent extracts the structured record, checks it for completeness, saves it, and can
edit it, search it, suggest follow-ups, and summarize it — all through the same chat panel.

---

## Architecture

```
React + Redux Toolkit(Frontend)
        │
        ▼
FastAPI Backend  ──────────────►  PostgreSQL
        │
        ▼
LangGraph Supervisor Agent
        │
        ├── Log Interaction Tool
        ├── Edit Interaction Tool
        ├── Search Interaction Tool
        ├── Suggest Follow-up Tool
        ├── Compliance Checker Tool
        ├── Generate Summary Tool
        │
        ▼
Groq API (llama-3.3-70b-versatile)
```

### LangGraph flow

```
START → classifier → (route on `action`) → one of six tool nodes → END
```

The classifier node asks the LLM which of six labels best matches the rep's
message (`log_interaction`, `edit_interaction`, `search_interaction`,
`suggest_followup`, `compliance_check`, `generate_summary`, or `general_chat`
as a fallback), then `add_conditional_edges` routes to the matching tool node.
Each tool node runs its own focused LLM call (extraction, parsing, or
generation) and/or a database operation, then returns a `reply` that's shown
in the chat panel. State is a single `CRMState` TypedDict threaded through the
whole graph — see `backend/app/langgraph/state.py`.

---

## Project layout

```
pharma-crm/
├── docker-compose.yml        # Postgres for local dev
├── backend/
│   ├── requirements.txt
│   ├── .env.example
│   └── app/
│       ├── main.py           # FastAPI app, CORS, router registration
│       ├── config.py         # Settings (env vars)
│       ├── database.py       # SQLAlchemy engine/session
│       ├── models/           # HCP, Interaction ORM models
│       ├── schemas/          # Pydantic request/response models
│       ├── api/              # /interaction, /search, /chat routes
│       ├── services/         # Shared DB logic used by both API + agent
│       └── langgraph/
│           ├── state.py      # CRMState TypedDict
│           ├── llm.py        # Shared ChatGroq client
│           ├── graph.py      # Supervisor graph: classifier + routing
│           └── tools/        # The six tools, one file each
└── frontend/
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── App.jsx
        ├── pages/Dashboard.jsx
        ├── components/       # InteractionForm, ChatPanel, ExtractedInfoCard, Header
        ├── redux/            # store.js + interactionSlice, chatSlice
        └── services/api.js   # axios client
```

---

## Setup

### 1. Database

```bash
docker compose up -d
```

This starts Postgres on `localhost:5432` with database `pharma_crm`,
user `crm_user`, password `crm_password` (matching `.env.example`).

### 2. Backend

```bash
cd backend
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# edit .env and set GROQ_API_KEY to your Groq API key
# (get one free at https://console.groq.com)

uvicorn app.main:app --reload --port 8000
```

Tables are created automatically on startup (`Base.metadata.create_all`).
Visit `http://localhost:8000/docs` for interactive API docs.

### 3. Frontend

```bash
cd frontend
npm install
npm run dev
```

Visit `http://localhost:5173`. Vite proxies `/api` requests to `http://localhost:8000`.

---

## Environment variables (`backend/.env`)

| Variable | Description | Example |
|---|---|---|
| `GROQ_API_KEY` | Your Groq API key | `gsk_...` |
| `GROQ_MODEL` | Groq model to use | `llama-3.3-70b-versatile` |
| `DATABASE_URL` | Postgres connection string | `postgresql://crm_user:crm_password@localhost:5432/pharma_crm` |
| `CORS_ORIGINS` | Comma-separated allowed origins | `http://localhost:5173` |

---

## API endpoints

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/interaction` | Create an interaction from the structured form |
| `GET` | `/api/interaction/{id}` | Fetch a single interaction |
| `PUT` | `/api/interaction/{id}` | Update an interaction directly |
| `GET` | `/api/search` | Query params: `hcp_name`, `product` |
| `POST` | `/api/chat` | Body: `{ message, active_interaction_id }` — runs the LangGraph agent |

---

## The six tools

1. **Log Interaction** — extracts structured fields (doctor, date, topics, products,
   materials, sentiment, follow-up) from free text via an LLM prompt, runs the
   compliance check, then saves an `HCP` + `Interaction` row.
2. **Edit Interaction** — parses an instruction like *"change sentiment from neutral
   to positive"* into a field/value update and applies it to the interaction currently
   in focus (or the most recent one).
3. **Search Interaction** — parses a query like *"show all meetings with Dr Sharma"*
   into filters and returns matching records.
4. **Suggest Follow-up** — given the interaction in focus, asks the LLM for 2–4
   concrete next actions for the rep.
5. **Compliance Checker** — verifies mandatory fields (HCP name, date, products) are
   present; used standalone and internally by Log Interaction before saving.
6. **Generate Executive Summary** (bonus) — writes a polished 2–4 sentence summary
   and stores it on the interaction record.

The classifier decides which of these to invoke based on the rep's chat message, so
the same chat panel handles all six workflows without the rep needing to pick a mode.

---

## Notes on scope

This favors a clean, demonstrable AI-first workflow over production hardening:
table creation happens via `Base.metadata.create_all` rather than Alembic migrations,
there's no auth layer, and "focus" state for edit/follow-up/summary is a single
`active_interaction_id` passed from the frontend rather than full multi-turn memory.
These are straightforward to add if this moved beyond an assignment/demo.
