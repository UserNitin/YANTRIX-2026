# Autonomous University Intelligence System

**YANTRIX 2026 — The Agentic AI Challenge**  
Alliance University, Bangalore  
*Imagine. Engineer. Autonomize.*

An autonomous agent that answers natural-language questions about university data. It plans SQL, runs **read-only** queries on the supplied SQLite database, analyses results, and shows insights with charts — not a static chatbot.

---

## What’s included

| Path | Purpose |
|------|---------|
| `web/` | **Deploy this to Vercel** — Next.js app (dashboard + agent) |
| `university_intelligence.db` | Source SQLite database (also copied into `web/data/`) |
| `app.py` + `agent/` + `db/` | Optional local Streamlit prototype |

### Capabilities

- Interactive dashboard with live metrics and charts
- Natural-language query workspace with conversational follow-ups
- Agent activity timeline (understand → plan → validate → execute → analyse → respond)
- SQL inspector and session query history
- Read-only SQL safety (mutations blocked)
- Gemini LLM mode (with heuristic fallback if no API key)

---

## Quick start (local — Vercel app)

```bash
cd web
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000).

### Gemini API key (local)

Create `web/.env.local`:

```env
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-3.1-flash-lite
```

Without a key, the app still works using the heuristic planner.

---

## Deploy on Vercel (step by step)

### 1. Push code to GitHub

Commit the project (do **not** commit `.env` / `.env.local` — they are gitignored) and push to a GitHub repository.

### 2. Create a Vercel project

1. Go to [https://vercel.com/new](https://vercel.com/new)
2. Sign in and **Import** your GitHub repo
3. Configure the project as below

### 3. Project settings (important)

| Setting | Value |
|---------|--------|
| **Framework Preset** | Next.js |
| **Root Directory** | `web` |
| **Build Command** | `npm run build` (default) |
| **Output Directory** | leave default (Next.js) |
| **Install Command** | `npm install` (default) |
| **Node.js Version** | 20.x or newer |

> If Root Directory is wrong (repo root instead of `web`), the deploy will fail.

### 4. Environment variables

In Vercel → **Project → Settings → Environment Variables**, add:

| Name | Value | Environments |
|------|--------|----------------|
| `LLM_PROVIDER` | `gemini` | Production, Preview, Development |
| `GEMINI_API_KEY` | *(your Gemini API key)* | Production, Preview, Development |
| `GEMINI_MODEL` | `gemini-3.1-flash-lite` | Production, Preview, Development |

Then **Redeploy** so the new variables apply.

### 5. Deploy

Click **Deploy**. After a successful build you get a URL like:

`https://your-project-name.vercel.app`

### Deploy via CLI (optional)

```bash
cd web
npx vercel login
npx vercel          # preview
npx vercel --prod   # production
```

When prompted, set the project root to the `web` folder (or run the CLI from inside `web`).

---

## After deploy — checklist

- [ ] Site opens and dashboard shows student/course metrics
- [ ] Charts load (department, attendance, fees, etc.)
- [ ] “Ask the Agent” answers a sample question
- [ ] Agent activity panel shows plan / execute / analyse steps
- [ ] Banner shows **LLM · GEMINI** (if env vars were set)
- [ ] Generated SQL is visible under “Inspect generated SQL”

### Sample questions

- How many students are there in each department?
- Show average attendance by course
- List students with outstanding fee payments
- Who are the top 10 performing students?
- Show attendance details for student U0001
- Compare assessment scores across departments

---

## Architecture

```
Browser (React UI)
    │
    ├── GET  /api/metrics   → live dashboard aggregates from SQLite
    └── POST /api/ask       → autonomous agent
              │
              ├── Gemini (plan + analyse)  or  heuristic planner
              ├── SQL safety (SELECT / WITH only)
              └── sql.js → university_intelligence.db (read-only)
```

### Database tables

`students` · `courses` · `enrollments` · `attendance` · `assessments` · `fee_payments`

---

## Optional: Streamlit (local only)

Streamlit cannot host on Vercel. For local demos only:

```bash
pip install -r requirements.txt
streamlit run app.py
```

Use the same Gemini variables in the root `.env` file.

---

## Tech stack

- **Frontend / host:** Next.js 16, React, Recharts, Vercel
- **Data:** SQLite via `sql.js` (bundled with the app)
- **LLM:** Google Gemini (`gemini-3.1-flash-lite`)
- **Agent:** Custom planner with read-only SQL validation

---

## Security notes

- Never commit API keys; use `.env.local` locally and Vercel env vars in production
- Database access is read-only; `INSERT` / `UPDATE` / `DELETE` / DDL are rejected
- If a key was shared publicly, rotate it in Google AI Studio and update Vercel

---

## Team / event

Built for **YANTRIX 2026 — The Agentic AI Challenge**, Alliance University, Bangalore.
