# CROPCAST AI — ML Evaluation Report

Trained: 2026-12-30  |  Data: **SAMPLE_DEMO** (synthetic, deterministic seed)

> Metrics are on labelled synthetic sample data, NOT real-world accuracy.

Chronological train/test splits only. Baselines always shown. Serving model remains the transparent seasonal-trend baseline until a trained model beats it on real imported data and an admin activates it.

## production — trained

```json
{
  "random_forest": {
    "MAE": 15224.39,
    "RMSE": 18339.74,
    "R2": 0.769,
    "WAPE_pct": 15.77,
    "MAPE_pct": 17.58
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

Test period: 2026-08-12 to 2026-12-30
```json
{
  "random_forest": {
    "MAE": 53.3,
    "RMSE": 84.07,
    "R2": 0.832,
    "WAPE_pct": 13.1,
    "MAPE_pct": 12.59
  },
  "seasonal_naive_baseline": {
    "MAE": 82.19,
    "RMSE": 114.25,
    "R2": 0.689,
    "WAPE_pct": 20.2,
    "MAPE_pct": 19.94
  },
  "test_observations": 1692
}
```

## price — trained

Test period: 2026-08-12 to 2026-12-30
```json
{
  "random_forest": {
    "MAE": 93.73,
    "RMSE": 115.85,
    "R2": 0.754,
    "WAPE_pct": 7.6,
    "MAPE_pct": 8.42
  },
  "seasonal_naive_baseline": {
    "MAE": 172.03,
    "RMSE": 209.96,
    "R2": 0.191,
    "WAPE_pct": 13.95,
    "MAPE_pct": 14.88
  },
  "test_observations": 1692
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
