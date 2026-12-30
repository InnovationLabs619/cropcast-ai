# Datasets

Registry with status per dataset (integrated-real / sample-only / needs-key /
manual-csv): `registry.json` — read `docs/dataset-documentation.md` first.

- `raw/open_meteo/` — real Open-Meteo daily weather JSON per district +
  `provenance.json` (CC BY 4.0, attribution required).
- `processed/weather_open_meteo_daily.csv` — 8,712 real district-days,
  2025-01-01–2026-12-27, source=OPEN_METEO. Refresh:
  `backend/.venv/bin/python scripts/fetch_weather.py`.
- `sample/` — CSV import templates (mandi prices/arrivals, production,
  weather). SAMPLE_DEMO seed data lives in the DB seed, not here.
- Real mandi prices need a free data.gov.in API key
  (`DATA_GOV_IN_API_KEY`), then `scripts/fetch_mandi_prices.py`.
  No prices/arrivals are fabricated anywhere in this repo.
