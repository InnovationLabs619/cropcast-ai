# Datasets — what is real, what is sample, what needs a key

Machine-readable registry: `ml/datasets/registry.json` (also `GET /api/datasets`).
Rule: sample rows are labelled `SAMPLE_DEMO` in DB/UI/API and are never
presented as real. Real rows carry their source label (`OPEN_METEO`,
`DATA_GOV_IN_AGMARKNET`, `AGMARKNET_CSV`, `DES_CSV`, …).

| Dataset | Status | Rows / range | Label | How to get / refresh |
|---|---|---|---|---|
| Daily weather, 12 districts (temp/rain/humidity) | **integrated-real** | 8,712 rows, 2025-01-01–2026-12-27 | `OPEN_METEO` | Open-Meteo archive API, free, no key. `scripts/fetch_weather.py`; admin `POST /api/admin/weather/refresh`. CC BY 4.0 — "Weather data by Open-Meteo.com". Raw JSON + provenance in `ml/datasets/raw/open_meteo/`, processed CSV in `ml/datasets/processed/`. ERA5 reanalysis at district HQ coordinates, not IMD stations; archive lags ~3–5 days; free API is non-commercial (commercial use needs an Open-Meteo subscription). |
| Tomato mandi prices, 12 markets | sample-only | 8,760 rows, 2025-01-01–2026-12-30 | `SAMPLE_DEMO` | Synthetic seed. Real path below. |
| Tomato mandi arrivals, 12 markets | sample-only | 8,760 rows | `SAMPLE_DEMO` | Synthetic seed with glut ramps. Real path below. |
| AGMARKNET prices via data.gov.in | **needs-key** | 0 | `DATA_GOV_IN_AGMARKNET` | Free key required — verified 2026-12-30: keyless API call returns HTTP 400 "Authorization field missing"; no official keyless CSV endpoint. Steps: register free at https://www.data.gov.in/ → My Account → generate API key → set `DATA_GOV_IN_API_KEY` in backend env → `scripts/fetch_mandi_prices.py` → admin CSV import. Resource `9ef84268-d588-465a-a308-a864a43d0070`, GODL-India licence. **Prices only — no arrival quantities in this resource.** |
| AGMARKNET arrival quantities | manual-csv | 0 | `AGMARKNET_CSV` | agmarknet.gov.in reports are publicly viewable without login, but no official bulk CSV/API endpoint was verified. Prepare CSV (template `ml/datasets/sample/mandi_arrivals_template.csv`) → admin import. Do not scrape undocumented endpoints without checking terms. |
| Production history (area/production/yield) | manual-csv (sample rows now) | 84 sample rows, 2019–2025 | `SAMPLE_DEMO` → `DES_CSV` | State-level tomato area/production is in DA&FW horticulture advance/final estimates (free PDFs via PIB) and older NHB downloads. No clean official district-wise tomato CSV for TS+AP verified. Extract → CSV → admin import. UPAg (upag.gov.in) may hold district APY; check reproduction terms before bulk use. |
| IMD weather | needs-key | 0 | `IMD_CSV` | api.imd.gov.in needs account/API key + IMD terms. Not blocking: Open-Meteo covers real weather. CSV import path exists. |
| eNAM prices | manual-csv | 0 | `ENAM_CSV` | Public dashboards, no documented public developer API verified. Cross-check source only. |
| Farmer registrations | integrated-real (first-party) | in-app | `self_reported` | Collected in the farmer app; seed rows are demo accounts. Coverage unknown — never extrapolated to district totals. |
| RAG knowledge base | integrated-real (curated) | 7 docs, 56 sections | `knowledge_base` | `backend/knowledge_base/*.md`; TF-IDF index via `scripts/build_rag_index.py`. General guidance; verify scheme specifics officially. |

## Import mechanics

Admin CSV import (`POST /api/admin/import`) validates schema/types/dates/units
(INR/kg→quintal, quintals→tonnes, acre→hectare), detects duplicates on
(market, date, source), and reports invalid rows per-row — nothing is silently
dropped. Templates: `ml/datasets/sample/`. After importing real prices/
arrivals, delete `SAMPLE_DEMO` rows for that dataset and retrain
(`scripts/train_models.py`) before claiming live forecast quality.
