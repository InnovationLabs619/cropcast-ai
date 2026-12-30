# ML methodology
Models: (1) production — historical-yield baseline vs RandomForest (year+area; same-year yield
excluded to avoid leakage). (2) arrivals, (3) price — seasonal-naive (lag-28) vs RandomForest on
lag1/7/14/28, rolling 7/28, day-of-year sin/cos, weekday. Chronological 80/20 splits per market,
pooled metrics MAE/RMSE/R²/WAPE/MAPE. (4) Glut risk — deterministic: Supply Index =
forecast arrivals / seasonal median ×100; MODERATE > seasonal p75; HIGH > p90 AND price forecast
< −2%. Backtested weekly (precision/recall/F1/confusion matrix). Serving forecast: seasonal-shape
+ damped-trend baseline with residual-based ~80% interval. Insufficient data (<30 obs) → no
forecast, explicit warning. Current metrics: ml/evaluation/report.md — on SAMPLE_DEMO data,
NOT real-world accuracy. XGBoost/LightGBM optional once real data volume justifies them.
Registered production is never extrapolated to district totals (coverage unknown).
