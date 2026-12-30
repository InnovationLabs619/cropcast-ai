"""ML training/evaluation on whatever data is in the DB (labelled SAMPLE_DEMO
until real imports). Chronological splits only; baselines always reported.
Models: production (baseline + RandomForest), arrivals & price (seasonal-naive
+ RandomForest on lag/rolling/calendar features), risk backtest classification."""
import json, math
from datetime import date
import numpy as np
from sqlalchemy.orm import Session
from ..models.models import Market, District, MandiPrice, MandiArrival, ProductionHistory, ModelRun

def _metrics(y, p):
    y, p = np.array(y, float), np.array(p, float)
    mae = float(np.mean(np.abs(y - p))); rmse = float(np.sqrt(np.mean((y - p) ** 2)))
    ss = float(np.sum((y - y.mean()) ** 2))
    r2 = float(1 - np.sum((y - p) ** 2) / ss) if ss else None
    wape = float(np.sum(np.abs(y - p)) / np.sum(np.abs(y)) * 100) if np.sum(np.abs(y)) else None
    mape = float(np.mean(np.abs((y - p) / np.where(y == 0, np.nan, y))) * 100)
    return {"MAE": round(mae, 2), "RMSE": round(rmse, 2), "R2": round(r2, 3) if r2 is not None else None,
            "WAPE_pct": round(wape, 2) if wape is not None else None, "MAPE_pct": round(mape, 2)}

def _features(series):
    """series [(date, value)] -> X, y, dates with lag/rolling/calendar features (no future leakage)."""
    vals = [v for _, v in series]; X, y, ds = [], [], []
    for i in range(28, len(vals)):
        d = series[i][0]
        X.append([vals[i-1], vals[i-7], vals[i-14], vals[i-28],
                  float(np.mean(vals[i-7:i])), float(np.mean(vals[i-28:i])),
                  math.sin(2*math.pi*d.timetuple().tm_yday/365), math.cos(2*math.pi*d.timetuple().tm_yday/365),
                  d.weekday()])
        y.append(vals[i]); ds.append(d)
    return np.array(X), np.array(y), ds

FEATURES = ["lag1","lag7","lag14","lag28","roll7","roll28","sin_doy","cos_doy","weekday"]

def _train_series_model(db, name, model_cls, field):
    from sklearn.ensemble import RandomForestRegressor
    all_y, all_rf, all_base, test_start, test_end = [], [], [], None, None
    for m in db.query(Market).all():
        rows = db.query(model_cls).filter_by(market_id=m.id).order_by(model_cls.record_date).all()
        series = [(r.record_date, getattr(r, field)) for r in rows]
        if len(series) < 200: continue
        X, y, ds = _features(series)
        split = int(len(X) * 0.8)  # chronological
        rf = RandomForestRegressor(n_estimators=120, random_state=42, n_jobs=-1)
        rf.fit(X[:split], y[:split])
        all_y += list(y[split:]); all_rf += list(rf.predict(X[split:]))
        # seasonal-naive baseline: value 7 days ago is feature lag7 column index 1... use lag28 seasonal proxy
        all_base += list(X[split:, 3])
        test_start = test_start or ds[split]; test_end = ds[-1]
    if not all_y:
        return {"model": name, "status": "insufficient_data", "warning": "Not enough history to train; baseline only."}
    metrics = {"random_forest": _metrics(all_y, all_rf), "seasonal_naive_baseline": _metrics(all_y, all_base),
               "test_observations": len(all_y)}
    db.add(ModelRun(model_name=name, model_version=f"{name}-rf-v1", algorithm="RandomForestRegressor",
                    dataset_version="SAMPLE_DEMO seed (replace with real imports)",
                    features=", ".join(FEATURES), metrics_json=json.dumps(metrics),
                    test_period=f"{test_start} to {test_end} (chronological 80/20)", is_active=False))
    db.commit()
    return {"model": name, "status": "trained", "metrics": metrics, "test_period": f"{test_start} to {test_end}"}

def _train_production(db):
    from sklearn.ensemble import RandomForestRegressor
    rows = db.query(ProductionHistory).order_by(ProductionHistory.year).all()
    data = [(r.year, r.cultivated_area_ha, r.yield_t_ha, r.production_t) for r in rows if r.production_t]
    if len(data) < 30:
        return {"model": "production", "status": "insufficient_data"}
    years = sorted(set(d[0] for d in data)); test_years = years[-2:]
    train = [d for d in data if d[0] not in test_years]; test = [d for d in data if d[0] in test_years]
    # features exclude same-year yield (leakage): year + area only
    Xtr = np.array([[d[0], d[1]] for d in train]); ytr = np.array([d[3] for d in train])
    Xte = np.array([[d[0], d[1]] for d in test]); yte = np.array([d[3] for d in test])
    rf = RandomForestRegressor(n_estimators=120, random_state=42).fit(Xtr, ytr)
    baseline = np.array([d[1] * float(np.mean([t[2] for t in train])) for d in test])  # area x historical mean yield
    metrics = {"random_forest": _metrics(yte, rf.predict(Xte)),
               "historical_yield_baseline": _metrics(yte, baseline), "test_observations": len(test)}
    db.add(ModelRun(model_name="production", model_version="production-rf-v1", algorithm="RandomForestRegressor",
                    dataset_version="SAMPLE_DEMO seed", features="year, cultivated_area_ha (yield excluded to avoid leakage)",
                    metrics_json=json.dumps(metrics), test_period=f"years {test_years}", is_active=False))
    db.commit()
    return {"model": "production", "status": "trained", "metrics": metrics}

def _risk_backtest(db):
    """Backtest: label a day 'glut' if arrivals > seasonal p90 and price fell over next 14d
    (label uses future only for evaluation, never as a feature). Rule predicts from trailing data."""
    tp = fp = fn = tn = 0
    for m in db.query(Market).all():
        arr = [(r.record_date, r.arrival_quantity) for r in
               db.query(MandiArrival).filter_by(market_id=m.id).order_by(MandiArrival.record_date).all()]
        prices = {r.record_date: r.modal_price for r in db.query(MandiPrice).filter_by(market_id=m.id).all()}
        vals = [v for _, v in arr]
        for i in range(365, len(arr) - 14, 7):  # weekly evaluation points, year of history first
            hist = sorted(vals[:i]); p75, p90 = hist[int(.75*len(hist))], hist[int(.90*len(hist))]
            recent_arr = float(np.mean(vals[i-14:i])); prev_arr = float(np.mean(vals[i-28:i-14]))
            d = arr[i][0]
            price_now = prices.get(d); future = [prices[arr[j][0]] for j in range(i, i+14) if arr[j][0] in prices]
            if not price_now or not future: continue
            actual_glut = recent_arr > p90 and float(np.mean(future)) < price_now * 0.97
            past_prices = [prices[arr[j][0]] for j in range(i-14, i) if arr[j][0] in prices]
            price_falling = bool(past_prices) and price_now < float(np.mean(past_prices)) * 0.98
            predicted = recent_arr > p90 and price_falling  # HIGH rule: p90 supply + falling price
            if predicted and actual_glut: tp += 1
            elif predicted: fp += 1
            elif actual_glut: fn += 1
            else: tn += 1
    prec = tp/(tp+fp) if tp+fp else None; rec = tp/(tp+fn) if tp+fn else None
    f1 = 2*prec*rec/(prec+rec) if prec and rec else None
    metrics = {"precision": round(prec,3) if prec is not None else None,
               "recall": round(rec,3) if rec is not None else None,
               "F1": round(f1,3) if f1 is not None else None,
               "confusion_matrix": {"TP":tp,"FP":fp,"FN":fn,"TN":tn},
               "note": "Heuristic risk rule backtest on SAMPLE_DEMO data; not a calibrated probability."}
    db.add(ModelRun(model_name="glut_risk", model_version="risk-rule-v1", algorithm="deterministic rule (p75/p90 + price trend)",
                    dataset_version="SAMPLE_DEMO seed", features="trailing arrivals vs seasonal percentiles",
                    metrics_json=json.dumps(metrics), test_period="weekly points after first 365 days", is_active=True))
    db.commit()
    return {"model": "glut_risk", "status": "evaluated", "metrics": metrics}

def train_all(db: Session):
    results = [_train_production(db),
               _train_series_model(db, "arrivals", MandiArrival, "arrival_quantity"),
               _train_series_model(db, "price", MandiPrice, "modal_price"),
               _risk_backtest(db)]
    return {"trained_at": str(date.today()), "data_label": "SAMPLE_DEMO",
            "warning": "Metrics are on labelled synthetic sample data, NOT real-world accuracy.",
            "results": results}
