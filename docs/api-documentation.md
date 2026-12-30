# API
Base `http://localhost:8000`, OpenAPI at `/docs`. Auth: `Authorization: Bearer <JWT>`.
Public: GET /api/health (status, data mix, serving model versions + holdout
metrics, weather rows by source, RAG status), /api/reference, /api/markets*,
/api/forecasts/*, /api/risk/*, /api/alerts, /api/datasets (dataset registry:
real vs sample vs needs-key), /api/rag/docs.
RAG: POST /api/rag/ask {question, language: "en"|"te"} → answer with
citations (doc title + section), retrieved chunks, mode
("extractive" without an LLM key; "llm" when OPENAI_API_KEY/GEMINI_API_KEY
is set in the backend env, grounded only in retrieved chunks), disclaimer.
Rate-limited by the global middleware (300 req/min/IP).
Auth: POST /api/auth/register|login, GET/POST /api/auth/profile.
Farmer: GET/POST/PUT/DELETE /api/farms, /api/crops/registrations; GET /api/farmer/dashboard|forecast|notifications.
Officer (approved): GET /api/officer/overview|districts|harvest-calendar|reports?report=risk|registrations|prices (CSV).
Admin: GET /api/admin/users, POST /api/admin/users/{id}/approve|role, POST /api/admin/import
(multipart: dataset_type, source, preview_only, file), GET /api/admin/imports|data-quality|models|model-evaluation|audit-logs,
POST /api/admin/models/train, POST /api/admin/alerts/regenerate,
POST /api/admin/weather/refresh?days=60 (fetches real Open-Meteo weather into
weather_records, source=OPEN_METEO; never touches SAMPLE_DEMO).
Errors: 401 unauthenticated, 403 wrong role/not owner/officer pending, 404, 409 duplicate email, 422 validation, 429 rate limit, 502 upstream fetch failure.
Forecast responses carry model_version, data_mix/data_label and a
not-a-guaranteed-price disclaimer.
