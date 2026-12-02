# University Intelligence — Vercel app

Next.js frontend + serverless API for the YANTRIX 2026 Autonomous University Intelligence System.

Full project docs: see the [root README](../README.md).

## Local

```bash
npm install
npm run dev
```

Copy `.env.example` → `.env.local` and set `GEMINI_API_KEY`.

## Vercel

1. Import the GitHub repo on [vercel.com/new](https://vercel.com/new)
2. **Root Directory:** `web`
3. **Framework:** Next.js
4. Add env vars:

```text
LLM_PROVIDER=gemini
GEMINI_API_KEY=your_key_here
GEMINI_MODEL=gemini-3.1-flash-lite
```

5. Deploy → open the `.vercel.app` URL

### CLI

```bash
npx vercel
npx vercel --prod
```

## Routes

| Route | Role |
|-------|------|
| `/` | Dashboard, Ask Agent, Query Explorer |
| `GET /api/metrics` | Live SQLite dashboard data |
| `POST /api/ask` | Natural-language agent |

## Layout

```text
web/
├── data/university_intelligence.db
├── src/app/api/metrics
├── src/app/api/ask
├── src/lib/          # db, agent, llm, safety, analytics
└── src/components/   # UI + charts
```
