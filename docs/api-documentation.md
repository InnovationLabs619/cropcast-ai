# API
Base `http://localhost:8000`, OpenAPI at `/docs`. Auth: `Authorization: Bearer <JWT>`.
Public: GET /api/health, /api/reference, /api/markets*, /api/forecasts/*, /api/risk/*, /api/alerts.
Auth: POST /api/auth/register|login, GET/POST /api/auth/profile.
Farmer: GET/POST/PUT/DELETE /api/farms, /api/crops/registrations; GET /api/farmer/dashboard|forecast|notifications.
Officer (approved): GET /api/officer/overview|districts|harvest-calendar|reports?report=risk|registrations|prices (CSV).
Admin: GET /api/admin/users, POST /api/admin/users/{id}/approve|role, POST /api/admin/import
(multipart: dataset_type, source, preview_only, file), GET /api/admin/imports|data-quality|models|model-evaluation|audit-logs,
POST /api/admin/models/train, POST /api/admin/alerts/regenerate.
Errors: 401 unauthenticated, 403 wrong role/not owner/officer pending, 404, 409 duplicate email, 422 validation, 429 rate limit.
