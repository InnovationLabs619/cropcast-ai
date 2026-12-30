# ML methodology

**Data mix (current): SAMPLE_DEMO mandi prices/arrivals/production (synthetic)
+ real OPEN_METEO weather features.** Holdout metrics measure fit to the
synthetic generator, NOT real-world accuracy. Full model card:
`ml/evaluation/report.md`.

## Models
1. **Production** — historical-yield baseline vs RandomForest (year+area;
   same-year yield excluded to avoid leakage). Baseline wins on sample data
   and serves until real DES data arrives.
2. **Arrivals** and 3. **Price** — pooled across 12 markets. Seasonal-naive
   (lag-28) baseline vs RandomForest vs HistGradientBoosting (sklearn;
   XGBoost/LightGBM not installed — not added, Render free-tier size).
   Features: lag1/7/14/28, rolling 7/28, day-of-year sin/cos, weekday,
   market_id, plus lagged real weather: rain_lag1, rain_sum_7d_lag,
   temp_avg_lag1, humidity_lag1 (Open-Meteo, district of the market).
   Chronological holdout = last 20% of dates; metrics MAE/RMSE/R²/WAPE/MAPE.
   Winner by holdout MAE is refit on all data and saved as serving artifact
   (`backend/app/artifacts/{price,arrivals}_model.joblib` + JSON model card,
   mirrored to `ml/saved_models/`). RF depth/leaf caps keep artifacts ~6 MB.
4. **Glut risk** — deterministic: Supply Index = forecast arrivals / seasonal
   median ×100; MODERATE > seasonal p75; HIGH > p90 AND price forecast
   falling >2%. Backtested weekly (precision/recall/F1/confusion matrix).
   Heuristic rule, not a calibrated probability.

## Serving
Forecast service loads the artifact when present and selected, predicts
recursively (predictions feed lag features), and approximates future weather
by district seasonal averages stored in the artifact — labelled in the API
response (`model_version`, `data_mix`, `source_note`). Any artifact problem
falls back to the transparent seasonal-trend baseline. Intervals are
approx. 80% from holdout residual spread. Insufficient data (<30 obs) → no
forecast, explicit warning. `/api/health` reports serving model versions,
data mix and holdout metrics. Registered production is never extrapolated to
district totals (coverage unknown).

## Retrain
```bash
backend/.venv/bin/python scripts/fetch_weather.py   # refresh real weather
backend/.venv/bin/python scripts/train_models.py    # local SQLite by default;
# set DATABASE_URL explicitly to train against another DB (never defaults
# to production Supabase)
```
After importing real AGMARKNET/DES data and deleting SAMPLE_DEMO rows,
retrain and only then claim live forecast quality.
