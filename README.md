# Autonomous University Intelligence System

**YANTRIX 2026 — The Agentic AI Challenge**  
Alliance University, Bangalore

Natural-language intelligence layer over `university_intelligence.db`.

## Hosted app (Vercel)

The production UI lives in **`web/`** (Next.js + serverless API routes). This is what you deploy to Vercel.

```bash
cd web
npm install
npm run dev      # http://localhost:3000
npm run build    # production build check
```

### Deploy on Vercel

1. Push the project to GitHub.
2. Import on [vercel.com/new](https://vercel.com/new).
3. Set **Root Directory** → `web`.
4. Deploy.
5. Optional: add `GROQ_API_KEY` (or OpenAI/Gemini) in Vercel → Settings → Environment Variables.

CLI:

```bash
cd web
npx vercel
```

## Local Streamlit version (optional)

The original Streamlit prototype remains at the repo root:

```bash
pip install -r requirements.txt
streamlit run app.py
```

Streamlit cannot run on Vercel’s serverless platform — use the `web/` Next.js app for hosting.

## Features

- Interactive dashboard with live SQLite metrics & charts
- Natural-language agent (plan → validate → execute → analyse)
- Agent activity timeline + SQL inspector
- Query session history
- Read-only SQL safety gate
- Works without an LLM key (heuristic planner); optional Groq / OpenAI / Gemini
# YANTRIX-2026
