# Pharma CRM — AI-first Interaction Logging

An AI-first CRM workflow for pharma sales reps: a structured logging form plus a
conversational assistant, backed by a **LangGraph LLM router** with six specialized
tools, running on **Groq** (`openai/gpt-oss-120b`), **FastAPI**, **PostgreSQL**,
and a **React + Redux** frontend.

The LangGraph router classifies each rep message with an LLM call and dispatches it
via conditional graph edges to one of six tool nodes (or `general_chat`).

Core workflow: instead of manually filling in every CRM field, a rep can describe
what happened in plain language (*"Met Dr. Sharma today, discussed CardioPlus, he
liked the trial data, shared a brochure, wants to meet again Tuesday"*). The
assistant extracts the structured fields into a **draft in the form** (it never
saves new interactions behind the rep's back), runs **required-field validation**,
and lets the rep review and click **Save Interaction**. Follow-up messages fill in
any missing draft fields, and saved records can be searched, edited, summarized, or
given follow-up suggestions from the same chat panel.

---

## Architecture

```
React + Redux Toolkit (Frontend)
        │
        ▼
FastAPI Backend (+ Bearer Token Auth) ───► PostgreSQL
        │
        ▼
LangGraph LLM Router
        │
        ├── Log Interaction (draft extraction — does not auto-save)
        ├── Edit Interaction (updates selected record)
        ├── Search Interaction (filters by normalized HCP + product)
        ├── Suggest Follow-up
        ├── Required-field Validation (compliance_check node)
        ├── Generate Summary
        │
        ▼
Groq API (openai/gpt-oss-120b)
```

### LangGraph flow

```
START → classifier → (route on `action`) → one of six tool nodes (or general_chat) → END
```

The classifier node asks the LLM which single label matches the rep's message
(`log_interaction`, `edit_interaction`, `search_interaction`, `suggest_followup`,
`compliance_check`, `generate_summary`, or `general_chat`). Conditional edges route
to the matching tool node, and model/JSON errors are caught and returned as clear
chat messages instead of HTTP 500s. State is a `CRMState` TypedDict threaded through
the graph — see `backend/app/langgraph/state.py`.

---

## Screenshots

### Draft Extraction, Required-Field Follow-up & Safety Guards
![Draft flow screenshot](docs/screenshots/draft-flow.png)

> Optional additional screenshots you can add to `docs/screenshots/`:
> - `docs/screenshots/login.png` — Login / Register screen
> - `docs/screenshots/search-edit.png` — Search results in chat & editing a selected record

---

## Measured Accuracy

Measured with `backend/eval/evaluate.py --delay 1.5` on `backend/eval/messages.json`
using `openai/gpt-oss-120b` (run date: `2026-12-22`):

- **Routing accuracy:** **40/40 (100.0%)** on completed calls *(10 of 50 messages — `#41`–`#50` — hit Groq `RateLimitError` during the same run).*
- **Invalid JSON:** **0/20** extractions.
- **Field extraction accuracy (strict exact match, `log_interaction` subset):**

| Field | Correct | Total | Accuracy |
|---|---:|---:|---:|
| `date` | 20 | 20 | 100.0% |
| `followup_date` | 4 | 4 | 100.0% |
| `followup_required` | 11 | 12 | 91.7% |
| `hcp_name` | 20 | 20 | 100.0% |
| `hospital` | 9 | 9 | 100.0% |
| `interaction_type` | 17 | 17 | 100.0% |
| `materials` | 1 | 3 | 33.3% |
| `products` | 17 | 20 | 85.0% |
| `sentiment` | 15 | 15 | 100.0% |
| `specialty` | 1 | 6 | 16.7% |

**Why the three lower scores happened (all strict-match formatting differences, not hallucinations):**
- `specialty` (1/6): the model returned practitioner titles (`cardiologist`, `pediatrician`, `dermatologist`, `endocrinologist`, `orthopedic surgeon`) instead of field names (`Cardiology`, `Pediatrics`, etc.).
- `products` (17/20): included formulation words (`"PediaVit drops"`, `"DermaCalm cream"`, `"AllergyFree nasal spray"`).
- `materials` (1/3): included the product name (`"DermaCalm cream brochure"`, `"JointFlex injection brochure"`).
- `followup_required` (11/12): 1 mismatch on a pricing-objection note (`#7`), where the model inferred a follow-up (`True`) instead of `False`.

---

## Project layout

```
pharma-crm/
├── docker-compose.yml        # Postgres for local dev
├── docs/
│   └── DEPLOY_AND_DEMO.md    # Deployment checklist + 2-minute demo script
├── backend/
│   ├── requirements.txt
│   ├── .env.example
│   ├── tests/                # Pytest suite (mocked LLM, in-memory SQLite)
│   ├── eval/                 # 50 labeled rep messages + real-model evaluator
│   └── app/
│       ├── main.py           # FastAPI app, CORS, router registration
│       ├── config.py         # Settings (env vars)
│       ├── database.py       # SQLAlchemy engine/session
│       ├── models/           # User, HCP, Interaction ORM models
│       ├── schemas/          # Pydantic request/response models
│       ├── api/              # /auth, /interaction, /search, /chat routes
│       ├── services/         # Shared DB logic (normalized HCP, owner scoping)
│       └── langgraph/
│           ├── state.py      # CRMState TypedDict
│           ├── llm.py        # Shared ChatGroq client
│           ├── utils.py      # IST date helper, ISO validation, JSON parsing
│           ├── graph.py      # LLM router graph + error handling
│           └── tools/        # The six tool nodes, one file each
└── frontend/
    ├── package.json
    ├── vite.config.js
    └── src/
        ├── App.jsx
        ├── pages/Dashboard.jsx
        ├── components/       # LoginForm, Header, InteractionForm, ChatPanel, ExtractedInfoCard
        ├── redux/            # store.js + interactionSlice, chatSlice
        └── services/api.js   # axios client with Bearer token interceptor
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

Requires **Python 3.10–3.12** (tested locally on Python 3.10.5; `psycopg2-binary>=2.9.10` is specified for Python 3.13 wheel compatibility).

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

### 4. Tests & Evaluation

```bash
# Unit tests (mocked LLM, in-memory SQLite — no Postgres or Groq key needed)
backend\venv\Scripts\python.exe -m pytest backend\tests\test_phase2_fixes.py -v

# Real-model evaluation on 50 rep messages
cd backend
venv\Scripts\python.exe eval\evaluate.py --delay 1.5
```

---

## Environment variables (`backend/.env`)

| Variable | Description | Example |
|---|---|---|
| `GROQ_API_KEY` | Your Groq API key | `gsk_...` |
| `GROQ_MODEL` | Groq model to use | `openai/gpt-oss-120b` |
| `DATABASE_URL` | Postgres connection string | `postgresql://crm_user:crm_password@localhost:5432/pharma_crm` |
| `CORS_ORIGINS` | Comma-separated allowed origins | `http://localhost:5173` |

---

## API endpoints

| Method | Path | Auth | Purpose |
|---|---|---|---|
| `POST` | `/api/auth/register` | No | Create a rep account and return a Bearer token |
| `POST` | `/api/auth/login` | No | Sign in and return a Bearer token |
| `POST` | `/api/auth/logout` | Yes | Invalidate the current token |
| `GET` | `/api/auth/me` | Yes | Return the signed-in rep |
| `POST` | `/api/interaction` | Yes | Create an interaction owned by the signed-in rep |
| `GET` | `/api/interaction/{id}` | Yes | Fetch one of the rep's interactions |
| `PUT` | `/api/interaction/{id}` | Yes | Update or clear fields (including HCP name/specialty/hospital) |
| `GET` | `/api/search` | Yes | Query params: `hcp_name`, `product` (filtered before limit) |
| `POST` | `/api/chat` | Yes | Body: `{ message, active_interaction_id, draft_data }` |

---

## The six tools

1. **Log Interaction** — extracts structured fields using today's date/weekday in `Asia/Kolkata`, validates ISO dates, merges with any incomplete `draft_data`, runs required-field validation, and **fills the form without auto-saving**.
2. **Edit Interaction** — parses an edit instruction into field updates and applies it to the **selected** interaction (asks which one if none is selected).
3. **Search Interaction** — extracts normalized HCP/product filters, filters before applying the 20-result limit, and returns formatted clickable results in chat.
4. **Suggest Follow-up** — proposes 2–4 concrete next actions for the selected interaction.
5. **Required-Field Validation (`compliance_check`)** — checks that mandatory fields (`hcp_name`, `date`, `products`) are present; does not perform regulatory/legal pharma compliance checks.
6. **Generate Executive Summary** — writes a 2–4 sentence CRM summary and saves it on the selected interaction.

---

## Limitations

- **Required-field validation only:** the `compliance_check` tool checks for missing fields (`hcp_name`, `date`, `products`); it is not a regulatory or MLR compliance engine.
- **No Alembic migrations:** schema creation uses `Base.metadata.create_all` plus a lightweight startup check for `interaction.owner_id`.
- **Basic auth:** uses PBKDF2-SHA256 password hashing and a single opaque DB-backed Bearer token per user (logging in on a second device invalidates the first; no refresh tokens, password reset, or SSO).
- **Scoped conversation state:** multi-turn context is limited to `active_interaction_id` and `draft_data` passed from the client — there is no persistent chat history across page reloads.
- **LLM reliability & rate limits:** Groq free-tier limits or transient outages return a friendly error message in chat rather than retrying with a fallback model.
- **Python compatibility:** tested locally on Python `3.10.5`; Python 3.13 wheel compatibility (`psycopg2-binary>=2.9.10`) is configured but not yet tested locally.

See [docs/DEPLOY_AND_DEMO.md](docs/DEPLOY_AND_DEMO.md) for deployment steps and a 2-minute demo script.
