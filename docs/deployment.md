# Deployment (not yet deployed — needs Charan's accounts)
1. Supabase: create project → run database/schema.sql, policies.sql, seed.sql → copy Postgres URL.
2. Backend (Render): root backend/, build `pip install -r requirements.txt psycopg[binary]`,
   start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`; env DATABASE_URL, JWT_SECRET,
   CORS_ORIGINS=https://<frontend>. 
3. Frontend (Vercel): root frontend/, build `npm run build`, output dist, env VITE_API_URL=https://<backend>.
4. Enable Supabase Auth per README; import real CSVs; retrain; delete SAMPLE_DEMO rows.
5. Schedule: nightly scripts/generate_forecasts.py + alert regeneration (cron/Render job).
