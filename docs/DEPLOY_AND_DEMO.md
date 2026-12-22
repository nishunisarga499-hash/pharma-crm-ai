# Deployment Guide & 2-Minute Demo Script

## Part 1: Deployment Checklist (Free / Low-Cost Portfolio Setup)

### 1. Database — Neon / Supabase / Render Postgres
1. Create a PostgreSQL database.
2. Copy its connection string (`DATABASE_URL`).

### 2. Backend — Render or Railway
- **Root directory:** `backend`
- **Build command:** `pip install -r requirements.txt`
- **Start command:** `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
- **Environment variables:**
  - `GROQ_API_KEY` — your Groq API key (keep secret, never commit)
  - `GROQ_MODEL` — `openai/gpt-oss-120b`
  - `DATABASE_URL` — Postgres URL from step 1
  - `CORS_ORIGINS` — your deployed frontend URL (e.g. `https://your-app.vercel.app`)
- Verify `https://<your-backend>/health` returns `{"status":"healthy"}`.

### 3. Frontend — Vercel or Netlify
- **Root directory:** `frontend`
- **Build command:** `npm run build`
- **Output directory:** `dist`
- If your frontend is hosted on a different domain than the backend, update `baseURL` in `frontend/src/services/api.js` (or read `import.meta.env.VITE_API_URL || '/api'`) and add a Vercel rewrite or set `VITE_API_URL=https://<your-backend>/api`.
- Make sure that exact frontend origin is listed in the backend's `CORS_ORIGINS`.

### 4. Pre-demo warm-up
- Render free tier sleeps after inactivity: open `/health` 1 minute before an interview or demo.
- Create a dedicated demo rep account (e.g. `demo_rep`) and avoid showing real keys or `.env` files on screen.

---

## Part 2: 2-Minute Demo Script

**0:00–0:20 — Login & Context**
- Open the app and sign in as your demo rep account.
- Say: *"This is an AI-first pharma CRM. Each rep signs in and only sees their own interactions. The backend uses FastAPI, PostgreSQL, and a LangGraph LLM router running on Groq (`openai/gpt-oss-120b`)."*

**0:20–0:55 — Incomplete Draft & Multi-Turn Extraction (no auto-save)**
- Type: `Met Dr. Sharma today, cardiologist at City General`
- Show the response asking for the missing required field (`Products Discussed`) and the partially filled form on the left.
- Reply: `CardioPlus, he liked the trial data, wants a follow-up next Tuesday`
- Highlight:
  1. Relative dates (`today`, `next Tuesday`) resolved to ISO dates in `Asia/Kolkata`.
  2. **Nothing was saved to the database yet** — the rep reviews the draft and clicks **Save Interaction**.

**0:55–1:20 — Safety Guard (no silent fallback) & Search**
- Click **New / Clear** so no record is in focus.
- Type: `change sentiment to positive`
- Show it asks *which* interaction you want instead of silently editing the latest record.
- Type: `show meetings with dr sharma` (lowercase, no period).
- Show normalized search returning clickable results right in the chat panel; click **Open #id** to load it into the form.

**1:20–1:45 — Edit, Summary & Follow-up**
- Clear or change a field (e.g., update **Hospital** or clear **Notes**) and click **Update Interaction #id**.
- Type: `summarize this interaction` and then `suggest follow-ups`.
- Point out how the summary updates the selected record and follow-ups give concrete next actions.

**1:45–2:00 — Engineering Rigor**
- Close by mentioning:
  - *"I backed the core bugs with a mocked pytest suite covering draft preservation, HCP normalization, product filtering before limit, owner isolation, and invalid JSON handling."*
  - *"And I built a 50-message eval script against the real model so I can measure routing and per-field extraction accuracy honestly."*
