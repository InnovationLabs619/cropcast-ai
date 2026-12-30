# CROPCAST AI — Predict the crop glut before the harvest

AI-powered tomato supply intelligence for **Telangana + Andhra Pradesh** (P04 — Early Warning
for a Crop Glut): farmer sowing registrations + mandi prices/arrivals + production history +
weather → production/arrival/price forecasts → explainable glut-risk alerts in English/Telugu.

> **Data honesty:** Mandi prices/arrivals/production are still a deterministic,
> clearly labelled **SAMPLE_DEMO** dataset (real district/mandi names,
> approximate city coordinates, synthetic time series) — real AGMARKNET prices
> need a free data.gov.in API key (see dataset table below). **Weather is real**:
> 8,712 daily rows from Open-Meteo (CC BY 4.0, no key) feed training features.
> Every UI screen, API response and report labels sample vs real vs predicted.
> No government partnership, accuracy claim or live price feed is claimed.

## Run locally

Backend (FastAPI, SQLite by default, auto-seeds sample data on first start):

```bash
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/uvicorn app.main:app --reload --port 8000
# API docs: http://localhost:8000/docs
```

Frontend (React + TypeScript + Vite):

```bash
cd frontend
npm install
npm run dev        # http://localhost:5173
npm run build      # production build (tsc + vite)
```

Datasets, ML training/evaluation, RAG index:

```bash
backend/.venv/bin/python scripts/fetch_weather.py        # REAL Open-Meteo weather (no key)
backend/.venv/bin/python scripts/fetch_mandi_prices.py   # real prices; needs DATA_GOV_IN_API_KEY
backend/.venv/bin/python scripts/train_models.py         # report + serving artifacts
backend/.venv/bin/python scripts/build_rag_index.py      # TF-IDF index over knowledge base
backend/.venv/bin/python scripts/generate_forecasts.py   # district risk table + alerts
cd backend && .venv/bin/python -m pytest tests/ -q
```

## Demo accounts (sample data only)

| Role | Email | Password |
|---|---|---|
| Farmer | farmer@cropcast.demo | farmer123 |
| Agricultural Officer | officer@cropcast.demo | officer123 |
| Admin | admin@cropcast.demo | admin123 |

Self-registration works too; new officers stay **pending** until an admin approves them.

## What's inside

- **Farmer app** (mobile-first, EN/తెలుగు toggle): dashboard cards, farm CRUD, tomato crop
  registration (expected production = area_ha × yield t/ha), mandi price explorer + comparison,
  7/14/30-day price forecast with uncertainty band, risk alerts with explanations, notifications.
- **Officer dashboard**: overview stats from DB, Leaflet risk map (12 districts + 12 mandis),
  district analysis, harvest calendar, market comparison, CSV exports + printable report.
- **Admin**: user/role management + officer approval, CSV upload with preview/validation/
  duplicate detection/per-row errors, import history, data-quality view, model training +
  evaluation, alert regeneration, audit logs.
- **Backend**: FastAPI + SQLAlchemy + Pydantic, JWT auth (PBKDF2), role + ownership checks,
  rate limiting, CORS, OpenAPI. SQLite locally; Postgres via `DATABASE_URL`.
- **ML**: production / arrivals / price models (seasonal-naive + historical-yield baselines vs
  RandomForest vs HistGradientBoosting, chronological holdout, MAE/RMSE/R²/WAPE/MAPE) with
  lagged **real Open-Meteo weather features** + deterministic glut-risk engine
  (Supply Index vs seasonal p75/p90; HIGH only with falling price forecast). Best price/arrivals
  model serves from a saved artifact (labelled SAMPLE_DEMO targets + real weather) with
  seasonal-trend baseline fallback. Model card: `ml/evaluation/report.md`.
- **Ask CROPCAST (RAG)**: farmer/officer chat over a curated knowledge base
  (`backend/knowledge_base/`, 7 docs incl. Telugu guide — cultivation calendar, glut actions,
  mandi system, govt schemes, post-harvest, methodology). TF-IDF retrieval, cited answers;
  extractive by default, optional OpenAI/Gemini generation grounded in retrieved chunks when
  `OPENAI_API_KEY`/`GEMINI_API_KEY` is set in the backend env.
- **Database**: `database/schema.sql` (17 entities), `database/policies.sql` (Supabase RLS),
  `database/seed.sql`, `database/migrations/`.

## Datasets — real vs sample vs needs-key

Full registry: `ml/datasets/registry.json` · `docs/dataset-documentation.md` · `GET /api/datasets`.

| Dataset | Status |
|---|---|
| Daily weather, 12 districts (Open-Meteo, CC BY 4.0) | ✅ **real**, 8,712 rows integrated |
| Mandi prices / arrivals / production | ⚠️ SAMPLE_DEMO synthetic |
| AGMARKNET prices (data.gov.in) | 🔑 needs free API key — register at data.gov.in → My Account → set `DATA_GOV_IN_API_KEY` |
| AGMARKNET arrivals, DES production, eNAM | 📄 manual CSV import (no verified keyless bulk feed) |
| IMD weather | 🔑 needs IMD key/terms (Open-Meteo covers weather meanwhile) |

## Connect real data / Supabase

1. Create a Supabase project; run `database/schema.sql`, `database/policies.sql`, `database/seed.sql`.
2. Set `DATABASE_URL=postgresql+psycopg://…` (install `psycopg[binary]`) and a strong `JWT_SECRET`.
3. Replace local demo auth with Supabase Auth: verify Supabase JWTs in
   `backend/app/security/auth.py` (`current_user`) and map `user_profiles.id` to `auth.uid()`;
   role/ownership checks stay unchanged. Never expose the service-role key to the frontend.
4. Import real data as admin (CSV templates in `ml/datasets/sample/`):
   AGMARKNET → `mandi_prices`/`mandi_arrivals`, DES → `production_history`, IMD → `weather`.
   Or via CLI: `scripts/import_data.py`. Rows keep source + import provenance; sample rows can
   then be deleted (`source='SAMPLE_DEMO'`) and models retrained.
5. Email/SMS/WhatsApp notifications are credential-gated (in-app works now); add provider keys
   in env and a sender in the notification service — do not fake delivery.

## Deployment

Frontend → Vercel (`VITE_API_URL` = backend URL). Backend → Render/Railway
(`uvicorn app.main:app --host 0.0.0.0 --port $PORT`). Database → Supabase.
See `docs/deployment.md`. Backend is live on Render + Supabase (2026-12-30);
later commits deploy only after push + approval.

## Docs

`docs/architecture.md` · `docs/api-documentation.md` · `docs/ml-methodology.md` ·
`docs/dataset-documentation.md` · `docs/deployment.md` · `ml/evaluation/report.md`
