# CROPCAST AI — ML Evaluation Report / Model Card

Trained: 2026-12-30
Data mix: **SAMPLE_DEMO mandi prices/arrivals/production (synthetic) + real OPEN_METEO weather features**
Weather source: OPEN_METEO processed CSV (real, CC BY 4.0) (8712 district-days available)

> Metrics are on labelled synthetic sample targets (weather features are real Open-Meteo data), NOT real-world accuracy.

Chronological holdout (last 20% of dates) for price/arrivals; baselines always shown. The best price/arrivals model by holdout MAE is refit on all data and saved as the serving artifact (`backend/app/artifacts/`, mirrored to `ml/saved_models/`); the forecast service falls back to the seasonal-trend baseline if no artifact is present. Production serving stays on the historical-yield baseline. XGBoost/LightGBM are not installed and were not added (Render free-tier size); HistGradientBoosting covers gradient boosting from sklearn.

## production — trained

Selected: **historical_yield_baseline**
Baseline serves production until real DES data arrives.

```json
{
  "random_forest": {
    "MAE": 15273.57,
    "RMSE": 18292.51,
    "R2": 0.77,
    "WAPE_pct": 15.82,
    "MAPE_pct": 17.68
  },
  "historical_yield_baseline": {
    "MAE": 11445.58,
    "RMSE": 14110.83,
    "R2": 0.863,
    "WAPE_pct": 11.85,
    "MAPE_pct": 12.85
  },
  "test_observations": 24
}
```

## arrivals — trained

Selected: **random_forest** (`arrivals-random_forest-v2-sample`) — serving artifact saved
Test period: 2026-08-11 to 2026-12-28 (chronological holdout)
Features: lag1, lag7, lag14, lag28, roll7, roll28, sin_doy, cos_doy, weekday, market_id, rain_lag1, rain_sum_7d_lag, temp_avg_lag1, humidity_lag1

```json
{
  "seasonal_naive_baseline": {
    "MAE": 81.65,
    "RMSE": 112.48,
    "R2": 0.689,
    "WAPE_pct": 20.15,
    "MAPE_pct": 19.94
  },
  "test_observations": 1680,
  "train_observations": 6720,
  "random_forest": {
    "MAE": 52.84,
    "RMSE": 81.22,
    "R2": 0.838,
    "WAPE_pct": 13.04,
    "MAPE_pct": 12.67
  },
  "hist_gradient_boosting": {
    "MAE": 53.38,
    "RMSE": 85.38,
    "R2": 0.821,
    "WAPE_pct": 13.17,
    "MAPE_pct": 12.67
  }
}
```

## price — trained

Selected: **random_forest** (`price-random_forest-v2-sample`) — serving artifact saved
Test period: 2026-08-11 to 2026-12-28 (chronological holdout)
Features: lag1, lag7, lag14, lag28, roll7, roll28, sin_doy, cos_doy, weekday, market_id, rain_lag1, rain_sum_7d_lag, temp_avg_lag1, humidity_lag1

```json
{
  "seasonal_naive_baseline": {
    "MAE": 171.52,
    "RMSE": 209.26,
    "R2": 0.184,
    "WAPE_pct": 13.89,
    "MAPE_pct": 14.74
  },
  "test_observations": 1680,
  "train_observations": 6720,
  "random_forest": {
    "MAE": 90.59,
    "RMSE": 109.37,
    "R2": 0.777,
    "WAPE_pct": 7.33,
    "MAPE_pct": 7.87
  },
  "hist_gradient_boosting": {
    "MAE": 92.29,
    "RMSE": 113.59,
    "R2": 0.76,
    "WAPE_pct": 7.47,
    "MAPE_pct": 8.2
  }
}
```

## glut_risk — evaluated


```json
{
  "precision": 0.273,
  "recall": 0.6,
  "F1": 0.375,
  "confusion_matrix": {
    "TP": 3,
    "FP": 8,
    "FN": 2,
    "TN": 599
  },
  "note": "Heuristic risk rule backtest on SAMPLE_DEMO data; not a calibrated probability."
}
```

## Limitations

- Targets are SAMPLE_DEMO (synthetic): holdout metrics measure how well models fit the synthetic generator, NOT real mandi behaviour.
- Weather features are real Open-Meteo reanalysis (CC BY 4.0); at serving time future weather is approximated by district seasonal averages.
- Retrain after importing real AGMARKNET prices/arrivals (data.gov.in key) and DES production; only then claim live forecast quality. Forecasts are never guaranteed prices.
- Glut-risk output is a heuristic rule, not a calibrated probability.
