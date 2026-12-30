"""ML training/evaluation on whatever data is in the DB.

Data mix (stated everywhere, never hidden): mandi prices/arrivals/production
are labelled SAMPLE_DEMO until real AGMARKNET/DES imports replace them;
weather features come from REAL Open-Meteo data (source=OPEN_METEO) when the
processed CSV or DB rows are present. Metrics on sample targets are NOT
real-world accuracy.

Models: production (historical-yield baseline vs RandomForest), price &
arrivals (seasonal-naive baseline vs RandomForest vs HistGradientBoosting on
lag/rolling/calendar + lagged weather features), glut-risk rule backtest.
Chronological splits only; weather features are lagged (no future leakage).
Best price/arrivals model by holdout MAE is refit on all data and saved as a
serving artifact (model_store) with a JSON model card.
"""
import json
import math
from collections import defaultdict
from datetime import date, timedelta
from pathlib import Path

import numpy as np
from sqlalchemy.orm import Session

from ..models.models import (District, MandiArrival, MandiPrice, Market,
                             ModelRun, ProductionHistory, WeatherRecord)
from .model_store import save_artifact

BASE_FEATURES = ["lag1", "lag7", "lag14", "lag28", "roll7", "roll28",
                 "sin_doy", "cos_doy", "weekday", "market_id"]
WEATHER_FEATURES = ["rain_lag1", "rain_sum_7d_lag", "temp_avg_lag1",
                    "humidity_lag1"]
FEATURES = BASE_FEATURES + WEATHER_FEATURES

DATA_MIX = ("SAMPLE_DEMO mandi prices/arrivals/production (synthetic) + "
            "real OPEN_METEO weather features")
DATA_MIX_NO_WEATHER = ("SAMPLE_DEMO mandi prices/arrivals/production "
                       "(synthetic); no weather features available")


def _metrics(y, p):
    y, p = np.array(y, float), np.array(p, float)
    mae = float(np.mean(np.abs(y - p)))
    rmse = float(np.sqrt(np.mean((y - p) ** 2)))
    ss = float(np.sum((y - y.mean()) ** 2))
    r2 = float(1 - np.sum((y - p) ** 2) / ss) if ss else None
    wape = float(np.sum(np.abs(y - p)) / np.sum(np.abs(y)) * 100) if np.sum(np.abs(y)) else None
    mape = float(np.nanmean(np.abs((y - p) / np.where(y == 0, np.nan, y))) * 100)
    return {"MAE": round(mae, 2), "RMSE": round(rmse, 2),
            "R2": round(r2, 3) if r2 is not None else None,
            "WAPE_pct": round(wape, 2) if wape is not None else None,
            "MAPE_pct": round(mape, 2)}


# ---------- weather ----------
def load_weather(db=None):
    """{(district, date): {...}} from processed Open-Meteo CSV, else DB."""
    from ..data_sources.open_meteo import load_processed_csv
    csv_path = (Path(__file__).resolve().parents[3] / "ml" / "datasets"
                / "processed" / "weather_open_meteo_daily.csv")
    weather = load_processed_csv(csv_path)
    if weather:
        return weather, "OPEN_METEO processed CSV (real, CC BY 4.0)"
    if db is not None:
        rows = db.query(WeatherRecord).filter_by(source="OPEN_METEO").all()
        districts = {d.id: d.name for d in db.query(District).all()}
        for r in rows:
            weather[(districts.get(r.district_id), r.observation_date)] = {
                "rainfall_mm": r.rainfall_mm,
                "temperature_avg": r.temperature_avg,
                "humidity": r.humidity, "source": "OPEN_METEO"}
        if weather:
            return weather, "OPEN_METEO weather_records in DB (real, CC BY 4.0)"
    return {}, None


def weather_features(weather, district, target_date):
    """Lagged weather features for predicting target_date (past only)."""
    def get(d, key):
        row = weather.get((district, d)) or {}
        value = row.get(key)
        return float(value) if value is not None else None
    rain_lag1 = get(target_date - timedelta(days=1), "rainfall_mm")
    rain_7d = [get(target_date - timedelta(days=k), "rainfall_mm")
               for k in range(1, 8)]
    temp_lag1 = get(target_date - timedelta(days=1), "temperature_avg")
    humidity_lag1 = get(target_date - timedelta(days=1), "humidity")
    if rain_lag1 is None or temp_lag1 is None or humidity_lag1 is None \
            or any(v is None for v in rain_7d):
        return None
    return [rain_lag1, float(sum(rain_7d)), temp_lag1, humidity_lag1]


def seasonal_weather(weather):
    """{district: {doy: [rain, temp, humidity]}} averages for serving."""
    buckets = defaultdict(lambda: defaultdict(list))
    for (district, d), row in weather.items():
        if row.get("rainfall_mm") is None:
            continue
        buckets[district][d.timetuple().tm_yday].append(
            [row["rainfall_mm"], row.get("temperature_avg") or 28.0,
             row.get("humidity") or 60.0])
    return {district: {str(doy): [round(float(np.mean([v[i] for v in vals])), 2)
                                  for i in range(3)]
                       for doy, vals in days.items()}
            for district, days in buckets.items()}


# ---------- feature builder (shared with serving) ----------
def feature_row(values, target_date, market_id, weather_row=None):
    """values: history ending day before target_date (oldest..newest)."""
    if len(values) < 28:
        return None
    doy = target_date.timetuple().tm_yday
    row = [values[-1], values[-7], values[-14], values[-28],
           float(np.mean(values[-7:])), float(np.mean(values[-28:])),
           math.sin(2 * math.pi * doy / 365), math.cos(2 * math.pi * doy / 365),
           target_date.weekday(), market_id]
    if weather_row is not None:
        row += list(weather_row)
    return row


def _dataset(db, model_cls, field, weather):
    X, y, ds, market_names = [], [], [], {}
    for m in db.query(Market).all():
        rows = (db.query(model_cls).filter_by(market_id=m.id)
                .order_by(model_cls.record_date).all())
        series = [(r.record_date, getattr(r, field)) for r in rows]
        if len(series) < 200:
            continue
        market_names[m.name] = m.id
        vals = [v for _d, v in series]
        for i in range(28, len(vals)):
            target = series[i][0]
            wrow = None
            if weather:
                wrow = weather_features(weather, m.district.name, target)
                if wrow is None:
                    continue
            X.append(feature_row(vals[:i], target, m.id, wrow))
            y.append(vals[i])
            ds.append(target)
    return np.array(X, float), np.array(y, float), ds, market_names


def _candidate_models():
    from sklearn.ensemble import (HistGradientBoostingRegressor,
                                  RandomForestRegressor)
    return {
        # Depth/leaf caps keep the serving artifact small enough for git +
        # Render free tier (unconstrained RF was ~170 MB per model).
        "random_forest": RandomForestRegressor(
            n_estimators=140, max_depth=14, min_samples_leaf=3,
            random_state=42, n_jobs=-1),
        "hist_gradient_boosting": HistGradientBoostingRegressor(
            max_iter=300, learning_rate=0.06, min_samples_leaf=10,
            random_state=42),
    }


def _train_series_model(db, name, model_cls, field, weather, weather_source,
                        save=True):
    X, y, ds, market_names = _dataset(db, model_cls, field, weather)
    if len(y) < 500:
        return {"model": name, "status": "insufficient_data",
                "warning": "Not enough history to train; baseline only."}
    features = FEATURES if weather else BASE_FEATURES
    unique_dates = sorted(set(ds))
    split_date = unique_dates[int(len(unique_dates) * 0.8)]
    train_idx = [i for i, d in enumerate(ds) if d < split_date]
    test_idx = [i for i, d in enumerate(ds) if d >= split_date]
    Xtr, ytr = X[train_idx], y[train_idx]
    Xte, yte = X[test_idx], y[test_idx]

    metrics = {"seasonal_naive_baseline": _metrics(yte, Xte[:, 3]),
               "test_observations": int(len(yte)),
               "train_observations": int(len(ytr))}
    fitted = {}
    for key, model in _candidate_models().items():
        model.fit(Xtr, ytr)
        fitted[key] = model
        metrics[key] = _metrics(yte, model.predict(Xte))

    candidates = {k: v["MAE"] for k, v in metrics.items()
                  if isinstance(v, dict) and "MAE" in v}
    best_key = min(candidates, key=candidates.get)
    selected_for_serving = best_key != "seasonal_naive_baseline"
    unit = "INR/quintal" if name == "price" else "tonnes/day"
    data_mix = DATA_MIX if weather else DATA_MIX_NO_WEATHER
    model_version = f"{name}-{best_key}-v2-sample"
    test_period = f"{ds[test_idx[0]]} to {ds[test_idx[-1]]} (chronological holdout)"

    artifact_files = []
    if save and selected_for_serving:
        final_model = _candidate_models()[best_key]
        final_model.fit(X, y)  # refit winner on all data for serving
        residuals = yte - fitted[best_key].predict(Xte)
        metadata = {
            "kind": name, "model_version": model_version,
            "algorithm": type(final_model).__name__,
            "selected_algorithm_key": best_key,
            "selected_for_serving": True,
            "trained_at": str(date.today()),
            "data_mix": data_mix,
            "data_label": "SAMPLE_DEMO targets + real OPEN_METEO weather"
                          if weather else "SAMPLE_DEMO",
            "weather_source": weather_source,
            "features": features, "unit": unit,
            "market_id_by_name": market_names,
            "metrics": metrics, "test_period": test_period,
            "residual_std": round(float(np.std(residuals)), 2),
            "seasonal_weather": seasonal_weather(weather) if weather else {},
            "limitations": [
                "Trained on SAMPLE_DEMO (synthetic) targets: holdout metrics "
                "are NOT real-world accuracy.",
                "Weather features are real Open-Meteo reanalysis; at serving "
                "time future weather is approximated by district seasonal "
                "averages.",
                "Retrain on real AGMARKNET prices/arrivals before claiming "
                "live forecast quality. Forecasts are not guaranteed prices.",
            ],
        }
        try:
            artifact_files = save_artifact(name, final_model, metadata)
        except Exception as e:
            artifact_files = [f"artifact save failed: {e}"]

    db.add(ModelRun(model_name=name, model_version=model_version,
                    algorithm=best_key, dataset_version=data_mix,
                    features=", ".join(features),
                    metrics_json=json.dumps(metrics),
                    test_period=test_period,
                    is_active=selected_for_serving))
    db.commit()
    return {"model": name, "status": "trained", "metrics": metrics,
            "selected_model": best_key,
            "selected_for_serving": selected_for_serving,
            "model_version": model_version, "features": features,
            "data_mix": data_mix, "test_period": test_period,
            "artifact_files": artifact_files}


def _train_production(db):
    from sklearn.ensemble import RandomForestRegressor
    rows = db.query(ProductionHistory).order_by(ProductionHistory.year).all()
    data = [(r.year, r.cultivated_area_ha, r.yield_t_ha, r.production_t)
            for r in rows if r.production_t]
    if len(data) < 30:
        return {"model": "production", "status": "insufficient_data"}
    years = sorted(set(d[0] for d in data))
    test_years = years[-2:]
    train = [d for d in data if d[0] not in test_years]
    test = [d for d in data if d[0] in test_years]
    Xtr = np.array([[d[0], d[1]] for d in train]); ytr = np.array([d[3] for d in train])
    Xte = np.array([[d[0], d[1]] for d in test]); yte = np.array([d[3] for d in test])
    rf = RandomForestRegressor(n_estimators=160, random_state=42).fit(Xtr, ytr)
    baseline = np.array([d[1] * float(np.mean([t[2] for t in train])) for d in test])
    metrics = {"random_forest": _metrics(yte, rf.predict(Xte)),
               "historical_yield_baseline": _metrics(yte, baseline),
               "test_observations": len(test)}
    db.add(ModelRun(model_name="production",
                    model_version="production-rf-v2-sample",
                    algorithm="RandomForestRegressor",
                    dataset_version="SAMPLE_DEMO production history",
                    features="year, cultivated_area_ha (yield excluded to avoid leakage)",
                    metrics_json=json.dumps(metrics),
                    test_period=f"years {test_years}", is_active=False))
    db.commit()
    return {"model": "production", "status": "trained", "metrics": metrics,
            "selected_model": "historical_yield_baseline",
            "note": "Baseline serves production until real DES data arrives."}


def _risk_backtest(db):
    tp = fp = fn = tn = 0
    for m in db.query(Market).all():
        arr = [(r.record_date, r.arrival_quantity) for r in
               db.query(MandiArrival).filter_by(market_id=m.id)
               .order_by(MandiArrival.record_date).all()]
        prices = {r.record_date: r.modal_price
                  for r in db.query(MandiPrice).filter_by(market_id=m.id).all()}
        vals = [v for _d, v in arr]
        for i in range(365, len(arr) - 14, 7):
            hist = sorted(vals[:i])
            p90 = hist[int(.90 * len(hist))]
            recent_arr = float(np.mean(vals[i-14:i]))
            d = arr[i][0]
            price_now = prices.get(d)
            future = [prices[arr[j][0]] for j in range(i, i + 14)
                      if arr[j][0] in prices]
            if not price_now or not future:
                continue
            actual_glut = recent_arr > p90 and float(np.mean(future)) < price_now * 0.97
            past_prices = [prices[arr[j][0]] for j in range(i - 14, i)
                           if arr[j][0] in prices]
            price_falling = bool(past_prices) and price_now < float(np.mean(past_prices)) * 0.98
            predicted = recent_arr > p90 and price_falling
            if predicted and actual_glut: tp += 1
            elif predicted: fp += 1
            elif actual_glut: fn += 1
            else: tn += 1
    prec = tp / (tp + fp) if tp + fp else None
    rec = tp / (tp + fn) if tp + fn else None
    f1 = 2 * prec * rec / (prec + rec) if prec and rec else None
    metrics = {"precision": round(prec, 3) if prec is not None else None,
               "recall": round(rec, 3) if rec is not None else None,
               "F1": round(f1, 3) if f1 is not None else None,
               "confusion_matrix": {"TP": tp, "FP": fp, "FN": fn, "TN": tn},
               "note": "Heuristic risk rule backtest on SAMPLE_DEMO data; "
                       "not a calibrated probability."}
    db.add(ModelRun(model_name="glut_risk", model_version="risk-rule-v1",
                    algorithm="deterministic rule (p75/p90 + price trend)",
                    dataset_version="SAMPLE_DEMO seed",
                    features="trailing arrivals vs seasonal percentiles",
                    metrics_json=json.dumps(metrics),
                    test_period="weekly points after first 365 days",
                    is_active=True))
    db.commit()
    return {"model": "glut_risk", "status": "evaluated", "metrics": metrics}


def train_all(db: Session, save_artifacts=True):
    weather, weather_source = load_weather(db)
    results = [_train_production(db),
               _train_series_model(db, "arrivals", MandiArrival,
                                   "arrival_quantity", weather,
                                   weather_source, save=save_artifacts),
               _train_series_model(db, "price", MandiPrice, "modal_price",
                                   weather, weather_source,
                                   save=save_artifacts),
               _risk_backtest(db)]
    return {"trained_at": str(date.today()),
            "data_label": "SAMPLE_DEMO targets + real OPEN_METEO weather"
                          if weather else "SAMPLE_DEMO",
            "data_mix": DATA_MIX if weather else DATA_MIX_NO_WEATHER,
            "weather_source": weather_source,
            "weather_rows_available": len(weather),
            "warning": "Metrics are on labelled synthetic sample targets "
                       "(weather features are real Open-Meteo data), NOT "
                       "real-world accuracy.",
            "results": results}
