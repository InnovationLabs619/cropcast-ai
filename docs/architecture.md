# Architecture
Monorepo: `frontend/` React+TS+Vite+Tailwind+Recharts+Leaflet · `backend/` FastAPI+SQLAlchemy ·
`ml/` datasets/evaluation · `database/` Supabase SQL+RLS · `scripts/` train/forecast/import.
Flow: farmer registrations + CSV imports (AGMARKNET/DES/IMD) → Postgres/SQLite →
forecast service (seasonal-trend baseline) + risk engine (supply index vs seasonal percentiles) →
alerts/notifications → farmer/officer/admin UIs. RF models train offline (admin endpoint or
scripts/train_models.py), metrics stored in model_runs; serving stays baseline until an admin
activates a validated model. Auth: local JWT now, Supabase Auth swap point documented in README.
Privacy: farmers see only own rows (API ownership checks + RLS policies); officers get aggregates.
