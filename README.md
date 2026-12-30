# CROPCAST AI — Predict the crop glut before the harvest

AI-powered tomato supply intelligence for **Telangana + Andhra Pradesh** (P04 — Early Warning
for a Crop Glut): farmer sowing registrations + mandi prices/arrivals + production history +
weather → production/arrival/price forecasts → explainable glut-risk alerts in English/Telugu.

> **Data honesty:** No Supabase or AGMARKNET/DES/IMD/eNAM credentials were available for this
> build. It runs end-to-end on a deterministic, clearly labelled **SAMPLE_DEMO** dataset
> (real district/mandi names, approximate city coordinates, synthetic time series).
> Every UI screen, API response and report labels sample vs actual vs predicted.
> Real data enters through the admin CSV import today; Supabase/Postgres connects via env vars.
> No government partnership, accuracy claim or live feed is claimed.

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

ML training/evaluation (writes `ml/evaluation/report.md` + `report.json`):

```bash
backend/.venv/bin/python scripts/train_models.py
backend/.venv/bin/python scripts/generate_forecasts.py   # district risk table + alerts
backend/.venv/bin/python scripts/import_data.py mandi_prices AGMARKNET_CSV path/to.csv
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
  RandomForest, chronological splits, MAE/RMSE/R²/WAPE/MAPE) + deterministic glut-risk engine
  (Supply Index vs seasonal p75/p90; HIGH only with falling price forecast). Serving forecast is
  the transparent seasonal-trend baseline until a trained model beats it on real data.
- **Database**: `database/schema.sql` (17 entities), `database/policies.sql` (Supabase RLS),
  `database/seed.sql`, `database/migrations/`.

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
See `docs/deployment.md`. **Not deployed yet** — no external accounts were authorized.

## Docs

`docs/architecture.md` · `docs/api-documentation.md` · `docs/ml-methodology.md` ·
`docs/dataset-documentation.md` · `docs/deployment.md` · `ml/evaluation/report.md`
