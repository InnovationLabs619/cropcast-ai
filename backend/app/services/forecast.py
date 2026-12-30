"""Forecast + explainable glut-risk engine.

Backend serving model: seasonal-naive + recent-trend blend (labelled baseline,
model_version 'baseline-seasonal-trend-v1'). RandomForest models are trained and
evaluated offline in ml/ (see ml/evaluation/report.md); the serving layer keeps
the transparent baseline until an RF model beats it on real data and is activated.
Risk engine is deterministic: Supply Index vs historical seasonal percentiles,
HIGH only when elevated supply coincides with a falling price forecast."""
import statistics
from datetime import date, timedelta
from sqlalchemy.orm import Session
from ..models.models import Market, District, MandiPrice, MandiArrival, CropRegistration

MODEL_VERSION = "baseline-seasonal-trend-v1"

def _series(db, model, market_id, field):
    rows = (db.query(model).filter(model.market_id == market_id)
            .order_by(model.record_date).all())
    return [(r.record_date, getattr(r, field)) for r in rows]

def forecast_series(series, horizon_days):
    """series: [(date, value)] sorted. Returns list of forecast points + meta."""
    if len(series) < 30:
        return None
    values = [v for _, v in series]; dates = [d for d, _ in series]
    last = dates[-1]
    recent = values[-14:]; recent_avg = statistics.mean(recent)
    prev_avg = statistics.mean(values[-28:-14]) if len(values) >= 28 else recent_avg
    daily_trend = (recent_avg - prev_avg) / 14.0
    # damp trend so it cannot run away over 30 days
    daily_trend = max(min(daily_trend, recent_avg * 0.01), -recent_avg * 0.01)
    by_date = dict(series)
    residuals = []
    for i in range(14, len(values)):
        pred = statistics.mean(values[i-14:i])
        residuals.append(values[i] - pred)
    sigma = statistics.pstdev(residuals[-180:]) if residuals else recent_avg * 0.15
    points = []
    for h in range(1, horizon_days + 1):
        target = last + timedelta(days=h)
        # seasonal shape from last year, applied as a ratio to the current level
        # (using last year's absolute level would mask an ongoing glut/price crash)
        ref_date = target - timedelta(days=365)
        seasonal_ref = by_date.get(ref_date)
        ref_window = [by_date[ref_date - timedelta(days=k)] for k in range(1, 29) if (ref_date - timedelta(days=k)) in by_date]
        trend_val = recent_avg + daily_trend * h
        if seasonal_ref and ref_window:
            ratio = seasonal_ref / statistics.mean(ref_window)
            val = 0.6 * trend_val + 0.4 * recent_avg * ratio
        else:
            val = trend_val
        val = max(val, 0.0)
        band = 1.28 * sigma * (1 + h / max(horizon_days, 1) * 0.5)  # ~80% interval, widening
        points.append({"date": str(target), "predicted": round(val, 1),
                       "lower": round(max(val - band, 0), 1), "upper": round(val + band, 1)})
    return {"points": points, "last_observed_date": str(last), "last_value": values[-1],
            "recent_avg": round(recent_avg, 1), "model_version": MODEL_VERSION,
            "interval_type": "approx. 80% interval from recent residual spread",
            "data_points": len(values)}

def market_forecast(db: Session, market_id: int, kind: str, horizon: int):
    if kind == "prices":
        series = _series(db, MandiPrice, market_id, "modal_price"); unit = "INR/quintal"
    else:
        series = _series(db, MandiArrival, market_id, "arrival_quantity"); unit = "tonnes/day"
    fc = forecast_series(series, horizon)
    if not fc:
        return {"market_id": market_id, "kind": kind, "warning": "Insufficient historical data (<30 observations); no forecast produced.",
                "points": [], "data_label": "insufficient_data"}
    fc.update({"market_id": market_id, "kind": kind, "unit": unit, "horizon_days": horizon,
               "generated_at": str(date.today()), "data_label": "predicted",
               "source_note": "Forecast from SAMPLE_DEMO history until real data is imported."})
    if fc["points"]:
        fc["predicted_avg"] = round(statistics.mean(p["predicted"] for p in fc["points"]), 1)
        fc["change_vs_recent_pct"] = round((fc["predicted_avg"] / fc["recent_avg"] - 1) * 100, 1) if fc["recent_avg"] else None
    return fc

def district_risk(db: Session, district: District):
    markets = db.query(Market).filter(Market.district_id == district.id).all()
    if not markets:
        return {"district_id": district.id, "district": district.name, "risk_level": "UNKNOWN",
                "reason": "No mandi mapped to this district yet.", "data_coverage": "none"}
    # aggregate arrivals across district markets by date
    agg = {}
    for m in markets:
        for d, v in _series(db, MandiArrival, m.id, "arrival_quantity"):
            agg[d] = agg.get(d, 0) + v
    series = sorted(agg.items())
    if len(series) < 120:
        return {"district_id": district.id, "district": district.name, "risk_level": "UNKNOWN",
                "reason": "Insufficient arrival history for a seasonal baseline.", "data_coverage": "limited"}
    fc = forecast_series(series, 14)
    forecast_avg = statistics.mean(p["predicted"] for p in fc["points"])
    today = series[-1][0]
    # historical seasonal window: same day-of-year ±21 days, excluding last 60 days
    seasonal_vals = [v for d, v in series
                     if abs((d.timetuple().tm_yday - today.timetuple().tm_yday + 182) % 365 - 182) <= 21
                     and (today - d).days > 60]
    if len(seasonal_vals) < 20:
        seasonal_vals = [v for _, v in series[:-60]]
    seasonal_vals.sort()
    def pct(p): return seasonal_vals[min(int(p * len(seasonal_vals)), len(seasonal_vals) - 1)]
    median, p75, p90 = statistics.median(seasonal_vals), pct(0.75), pct(0.90)
    supply_index = round(forecast_avg / median * 100, 1) if median else None
    # price trend across district markets
    price_changes = []
    for m in markets:
        pf = market_forecast(db, m.id, "prices", 14)
        if pf.get("change_vs_recent_pct") is not None:
            price_changes.append(pf["change_vs_recent_pct"])
    price_change = round(statistics.mean(price_changes), 1) if price_changes else None
    # registered cultivation signal
    regs = db.query(CropRegistration).join(CropRegistration.farm).filter(
        CropRegistration.farm.has(district=district.name)).all() if False else []
    from ..models.models import Farm
    regs = (db.query(CropRegistration).join(Farm, CropRegistration.farm_id == Farm.id)
            .filter(Farm.district == district.name).all())
    reg_area_ha = round(sum(r.area_hectares or 0 for r in regs), 2)
    reg_production = round(sum(r.expected_production_t or 0 for r in regs), 1)
    factors = []
    if forecast_avg > p90:
        factors.append(f"Forecast arrivals ({forecast_avg:.0f} t/day) exceed the historical seasonal 90th percentile ({p90:.0f} t/day).")
    elif forecast_avg > p75:
        factors.append(f"Forecast arrivals ({forecast_avg:.0f} t/day) exceed the historical seasonal 75th percentile ({p75:.0f} t/day).")
    else:
        factors.append(f"Forecast arrivals ({forecast_avg:.0f} t/day) are within the normal seasonal range (median {median:.0f} t/day).")
    if price_change is not None:
        factors.append(f"14-day modal price forecast change: {price_change:+.1f}% vs recent average.")
    if regs:
        factors.append(f"{len(regs)} farmer crop registrations in this district cover {reg_area_ha} ha "
                       f"(~{reg_production} t expected production, self-reported).")
    if forecast_avg > p90 and price_change is not None and price_change < -2:
        level = "HIGH"
    elif forecast_avg > p75:
        level = "MODERATE"
    else:
        level = "LOW"
    return {"district_id": district.id, "district": district.name,
            "state": district.state.name if district.state else None,
            "latitude": district.latitude, "longitude": district.longitude,
            "risk_level": level, "supply_index": supply_index,
            "forecast_arrivals_t_day": round(forecast_avg, 1),
            "seasonal_median_t_day": round(median, 1), "seasonal_p75_t_day": round(p75, 1),
            "seasonal_p90_t_day": round(p90, 1),
            "predicted_price_change_pct": price_change,
            "registered_area_ha": reg_area_ha, "registered_production_t": reg_production,
            "registrations": len(regs), "factors": factors,
            "explanation": " ".join(factors),
            "recommendation": ("Compare nearby mandi prices, check alternative market demand, monitor updated "
                               "arrivals and consult the local agricultural officer before deciding where/when to sell."),
            "data_coverage": "sample_demo_history + self-reported registrations (coverage incomplete)",
            "model_version": MODEL_VERSION, "generated_at": str(date.today()),
            "forecast_period": f"next 14 days from {today}", "data_label": "predicted_from_sample"}
