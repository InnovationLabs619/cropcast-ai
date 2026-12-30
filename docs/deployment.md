# Deployment

Current state (2026-12-30): backend live on Render
(https://cropcast-ai-api.onrender.com, blueprint `render.yaml`, rootDir
`backend/`), database Supabase Postgres, code in
github.com/InnovationLabs619/cropcast-ai. Frontend Vercel deploy was in
progress separately. **Code changes after that date are committed locally
only until pushed/deployed by Charan's approval.**

Notes for the RAG/datasets/models extension:
- Artifacts and knowledge base live **inside `backend/`**
  (`backend/app/artifacts/*.joblib`, `backend/knowledge_base/*.md`) because
  Render's rootDir is `backend/` — they deploy with the backend. `ml/` and
  `scripts/` are repo-side only; `/api/datasets` degrades gracefully when
  the registry file is absent from the deployment.
- Backend requirements unchanged (sklearn/joblib/httpx already present);
  artifacts ~6 MB each, RAG index ~0.1 MB — fine for Render free tier.
  Free tier sleeps when idle; first request ~50 s.
- Optional env vars (backend only, never frontend/git):
  `OPENAI_API_KEY`/`OPENAI_MODEL`, `GEMINI_API_KEY`/`GEMINI_MODEL` (RAG
  generated answers; extractive cited answers work without),
  `DATA_GOV_IN_API_KEY` (real AGMARKNET prices via data.gov.in).
  Open-Meteo weather needs no key.
- After deploying new code: as admin, `POST /api/admin/weather/refresh`
  to load real OPEN_METEO weather into Supabase `weather_records`
  (labelled, deduped; SAMPLE_DEMO weather untouched), then optionally
  `POST /api/admin/models/train`.
- Frontend (Vercel): root `frontend/`, build `npm run build`, output dist,
  env `VITE_API_URL=https://cropcast-ai-api.onrender.com`; add the Vercel
  origin to backend `CORS_ORIGINS`.
- Schedule (future): nightly weather refresh + alert regeneration.
