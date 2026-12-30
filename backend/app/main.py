"""CROPCAST AI backend — FastAPI. Local demo auth + SQLite by default;
Supabase Postgres/Auth via env vars in production (docs/deployment.md)."""
import json, os, statistics, time
from collections import defaultdict
from datetime import date, timedelta
from fastapi import FastAPI, Depends, HTTPException, UploadFile, File, Form, Query, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, JSONResponse
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session
from sqlalchemy import func

from .database.db import Base, engine, get_db, SessionLocal
from .models.models import *
from .security.auth import hash_password, verify_password, create_token, current_user, require_role
from .services.seed import seed
from .services.forecast import market_forecast, district_risk, MODEL_VERSION
from .services.preprocessing import to_hectares
from .data_sources.base import parse_csv, import_rows, SCHEMAS

app = FastAPI(title="CROPCAST AI API", version="1.0.0",
              description="Tomato supply/price forecasting & crop-glut early warning for Telangana + Andhra Pradesh. Seeded data is labelled SAMPLE_DEMO.")
app.add_middleware(CORSMiddleware, allow_origins=os.getenv("CORS_ORIGINS", "http://localhost:5173").split(","),
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

_hits = defaultdict(list)
@app.middleware("http")
async def rate_limit(request: Request, call_next):
    ip = request.client.host if request.client else "unknown"
    now = time.time(); _hits[ip] = [t for t in _hits[ip] if now - t < 60]
    if len(_hits[ip]) > 300:
        return JSONResponse({"detail": "Rate limit exceeded"}, status_code=429)
    _hits[ip].append(now)
    return await call_next(request)

@app.on_event("startup")
def startup():
    Base.metadata.create_all(engine)
    db = SessionLocal()
    try:
        result = seed(db)
        # Also generate when data was seeded externally (e.g. Supabase SQL)
        # but no active alerts exist yet.
        if not result.get("already_seeded") or not db.query(RiskAlert).filter_by(status="active").count():
            generate_alerts(db)
    finally:
        db.close()

def audit(db, actor_id, action, details=""):
    db.add(AuditLog(actor_id=actor_id, action=action, details=details)); db.commit()

def generate_alerts(db: Session):
    """Run risk engine for all districts; store alerts + notify demo farmer/officer."""
    db.query(RiskAlert).filter(RiskAlert.status == "active").update({"status": "superseded"})
    created = []
    for d in db.query(District).all():
        r = district_risk(db, d)
        if r["risk_level"] in ("HIGH", "MODERATE"):
            db.add(RiskAlert(district_id=d.id, risk_level=r["risk_level"], supply_index=r["supply_index"],
                             predicted_price_change_pct=r["predicted_price_change_pct"],
                             alert_reason=r["explanation"], supporting_metrics=json.dumps(r),
                             forecast_period=r["forecast_period"]))
            created.append(r)
    db.commit()
    for u in db.query(User).filter(User.email.in_(["farmer@cropcast.demo", "officer@cropcast.demo"])).all():
        for r in created:
            if r["risk_level"] == "HIGH":
                db.add(Notification(user_id=u.id, title=f"{r['risk_level']} tomato supply risk — {r['district']}",
                    message_en=f"Supply index {r['supply_index']} in {r['district']}. {r['recommendation']}",
                    message_te=f"{r['district']} lo tomato supply risk ekkuva (supply index {r['supply_index']}). Daggara mandi rates compare cheyyandi, agriculture officer ni adagandi."))
        # harvest approaching
        for c in db.query(CropRegistration).filter(CropRegistration.farmer_id == u.id).all():
            if c.expected_harvest_date and 0 <= (c.expected_harvest_date - date.today()).days <= 45:
                db.add(Notification(user_id=u.id, title="Harvest approaching",
                    message_en=f"Your {c.variety or 'tomato'} crop harvest is expected around {c.expected_harvest_date}. Check mandi prices before selling.",
                    message_te=f"Meeru pettina tomato panta harvest {c.expected_harvest_date} aasapaasalo undi. Amme mundu mandi rate chudandi."))
    db.commit()
    return created

# ---------- schemas ----------
class RegisterIn(BaseModel):
    full_name: str; email: str; password: str = Field(min_length=6); phone: str = ""
    role: str = "farmer"; state: str = ""; district: str = ""; village: str = ""
    preferred_language: str = "en"; designation: str = ""
class LoginIn(BaseModel): email: str; password: str
class FarmIn(BaseModel):
    name: str; state: str = ""; district: str = ""; village: str = ""
    land_area: float = 0; area_unit: str = "acre"; latitude: float | None = None
    longitude: float | None = None; irrigation_method: str = ""; soil_type: str = ""
class CropIn(BaseModel):
    farm_id: int; crop_name: str = "Tomato"; variety: str = ""; cultivated_area: float = Field(gt=0)
    area_unit: str = "acre"; sowing_date: date | None = None; expected_harvest_date: date | None = None
    irrigation_type: str = ""; estimated_yield_t_ha: float = 24.0

def user_out(u: User):
    return {"id": u.id, "full_name": u.full_name, "email": u.email, "phone": u.phone, "role": u.role,
            "state": u.state, "district": u.district, "village": u.village,
            "preferred_language": u.preferred_language, "designation": u.designation,
            "verification_status": u.verification_status}
def farm_out(f: Farm):
    return {"id": f.id, "farmer_id": f.farmer_id, "name": f.name, "state": f.state, "district": f.district,
            "village": f.village, "land_area": f.land_area, "area_unit": f.area_unit,
            "latitude": f.latitude, "longitude": f.longitude, "irrigation_method": f.irrigation_method, "soil_type": f.soil_type}
def crop_out(c: CropRegistration):
    return {"id": c.id, "farmer_id": c.farmer_id, "farm_id": c.farm_id, "farm_name": c.farm.name if c.farm else None,
            "district": c.farm.district if c.farm else None, "crop_name": c.crop_name, "variety": c.variety,
            "cultivated_area": c.cultivated_area, "area_unit": c.area_unit, "area_hectares": c.area_hectares,
            "sowing_date": str(c.sowing_date) if c.sowing_date else None,
            "expected_harvest_date": str(c.expected_harvest_date) if c.expected_harvest_date else None,
            "irrigation_type": c.irrigation_type, "estimated_yield_t_ha": c.estimated_yield_t_ha,
            "expected_production_t": c.expected_production_t, "verification_status": c.verification_status,
            "production_basis": "estimated = area_ha x farmer-reported yield"}

# ---------- public / auth ----------
@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    from .services.model_store import serving_info
    weather_sources = {s: c for s, c in db.query(
        WeatherRecord.source, func.count(WeatherRecord.id))
        .group_by(WeatherRecord.source).all()}
    return {"status": "ok", "service": "cropcast-ai", "data_label": "SAMPLE_DEMO",
            "data_mix": "SAMPLE_DEMO mandi prices/arrivals + real OPEN_METEO weather features",
            "markets": db.query(Market).count(),
            "price_rows": db.query(MandiPrice).count(),
            "weather_rows_by_source": weather_sources,
            "models": serving_info(),
            "rag": {"endpoint": "/api/rag/ask", "docs": "/api/rag/docs",
                    "llm_configured": bool(os.getenv("OPENAI_API_KEY")
                                           or os.getenv("GEMINI_API_KEY"))}}

@app.get("/api/datasets")
def datasets():
    """Dataset registry: real vs sample vs needs-key, honestly labelled."""
    from pathlib import Path as _Path
    registry_path = (_Path(__file__).resolve().parents[2] / "ml" / "datasets"
                     / "registry.json")
    try:
        return json.loads(registry_path.read_text())
    except (OSError, json.JSONDecodeError):
        return {"datasets": [], "note": "Registry file not present in this "
                "deployment (ml/ is outside the backend root); see "
                "docs/dataset-documentation.md in the repo."}

class RagAskIn(BaseModel):
    question: str = Field(min_length=3, max_length=1000)
    language: str = "en"

@app.post("/api/rag/ask")
def rag_ask(body: RagAskIn):
    from .services.rag import ask
    return ask(body.question, language=body.language)

@app.get("/api/rag/docs")
def rag_docs():
    from .services.rag import list_docs
    return list_docs()

@app.get("/api/reference")
def reference(db: Session = Depends(get_db)):
    states = []
    for s in db.query(State).all():
        states.append({"id": s.id, "name": s.name, "code": s.code,
                       "districts": [{"id": d.id, "name": d.name, "latitude": d.latitude, "longitude": d.longitude}
                                     for d in db.query(District).filter_by(state_id=s.id).all()]})
    markets = [{"id": m.id, "name": m.name, "district": m.district.name, "district_id": m.district_id,
                "state": m.district.state.name, "latitude": m.latitude, "longitude": m.longitude, "source": m.source}
               for m in db.query(Market).all()]
    return {"states": states, "markets": markets, "data_label": "SAMPLE_DEMO reference data"}

@app.post("/api/auth/register")
def register(body: RegisterIn, db: Session = Depends(get_db)):
    if body.role not in ("farmer", "officer"):
        raise HTTPException(422, "Self-registration is for farmer/officer only; admin is provisioned")
    if db.query(User).filter_by(email=body.email.lower()).first():
        raise HTTPException(409, "Email already registered")
    u = User(full_name=body.full_name, email=body.email.lower(), phone=body.phone,
             password_hash=hash_password(body.password), role=body.role, state=body.state,
             district=body.district, village=body.village, preferred_language=body.preferred_language,
             designation=body.designation or None,
             verification_status="pending" if body.role == "officer" else "approved")
    db.add(u); db.commit(); db.refresh(u)
    return {"token": create_token(u), "user": user_out(u),
            "note": "Officer accounts need admin approval before officer dashboards unlock." if body.role == "officer" else None}

@app.post("/api/auth/login")
def login(body: LoginIn, db: Session = Depends(get_db)):
    u = db.query(User).filter_by(email=body.email.lower()).first()
    if not u or not verify_password(body.password, u.password_hash):
        raise HTTPException(401, "Invalid email or password")
    return {"token": create_token(u), "user": user_out(u)}

@app.get("/api/auth/profile")
def profile(user: User = Depends(current_user)): return user_out(user)

@app.post("/api/auth/profile")
def update_profile(body: dict, user: User = Depends(current_user), db: Session = Depends(get_db)):
    for k in ("full_name", "phone", "state", "district", "village", "preferred_language"):
        if k in body: setattr(user, k, body[k])
    db.commit(); return user_out(user)

# ---------- farms & crops ----------
@app.get("/api/farms")
def list_farms(user: User = Depends(current_user), db: Session = Depends(get_db)):
    q = db.query(Farm) if user.role == "admin" else db.query(Farm).filter_by(farmer_id=user.id)
    return [farm_out(f) for f in q.all()]

@app.post("/api/farms")
def create_farm(body: FarmIn, user: User = Depends(require_role("farmer", "admin")), db: Session = Depends(get_db)):
    f = Farm(farmer_id=user.id, **body.model_dump()); db.add(f); db.commit(); db.refresh(f); return farm_out(f)

def _own_farm(db, farm_id, user):
    f = db.query(Farm).get(farm_id)
    if not f: raise HTTPException(404, "Farm not found")
    if user.role != "admin" and f.farmer_id != user.id: raise HTTPException(403, "Not your farm")
    return f

@app.put("/api/farms/{farm_id}")
def update_farm(farm_id: int, body: FarmIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    f = _own_farm(db, farm_id, user)
    for k, v in body.model_dump().items(): setattr(f, k, v)
    db.commit(); return farm_out(f)

@app.delete("/api/farms/{farm_id}")
def delete_farm(farm_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    f = _own_farm(db, farm_id, user)
    db.query(CropRegistration).filter_by(farm_id=f.id).delete(); db.delete(f); db.commit()
    return {"deleted": farm_id}

@app.get("/api/crops/registrations")
def list_crops(user: User = Depends(current_user), db: Session = Depends(get_db)):
    q = db.query(CropRegistration) if user.role in ("admin", "officer") else db.query(CropRegistration).filter_by(farmer_id=user.id)
    return [crop_out(c) for c in q.order_by(CropRegistration.expected_harvest_date).all()]

def _apply_crop(c: CropRegistration, body: CropIn):
    ha = to_hectares(body.cultivated_area, body.area_unit)
    for k, v in body.model_dump().items(): setattr(c, k, v)
    c.area_hectares = round(ha, 4)
    c.expected_production_t = round(ha * body.estimated_yield_t_ha, 2)  # area_ha x yield t/ha
    return c

@app.post("/api/crops/registrations")
def create_crop(body: CropIn, user: User = Depends(require_role("farmer", "admin")), db: Session = Depends(get_db)):
    _own_farm(db, body.farm_id, user)
    c = _apply_crop(CropRegistration(farmer_id=user.id), body)
    db.add(c); db.commit(); db.refresh(c); return crop_out(c)

@app.put("/api/crops/registrations/{crop_id}")
def update_crop(crop_id: int, body: CropIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = db.query(CropRegistration).get(crop_id)
    if not c: raise HTTPException(404, "Crop registration not found")
    if user.role != "admin" and c.farmer_id != user.id: raise HTTPException(403, "Not your crop registration")
    _apply_crop(c, body); db.commit(); return crop_out(c)

@app.delete("/api/crops/registrations/{crop_id}")
def delete_crop(crop_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = db.query(CropRegistration).get(crop_id)
    if not c: raise HTTPException(404, "Crop registration not found")
    if user.role != "admin" and c.farmer_id != user.id: raise HTTPException(403, "Not your crop registration")
    db.delete(c); db.commit(); return {"deleted": crop_id}

# ---------- markets ----------
@app.get("/api/markets")
def markets(db: Session = Depends(get_db)): return reference(db)["markets"]

@app.get("/api/markets/prices")
def market_prices(market_id: int | None = None, state: str | None = None, district: str | None = None,
                  days: int = Query(180, le=1095), limit: int = Query(2000, le=5000), db: Session = Depends(get_db)):
    since = date.today() - timedelta(days=days)
    q = db.query(MandiPrice).join(Market).join(District).join(State).filter(MandiPrice.record_date >= since)
    if market_id: q = q.filter(MandiPrice.market_id == market_id)
    if state: q = q.filter(State.name == state)
    if district: q = q.filter(District.name == district)
    rows = q.order_by(MandiPrice.record_date).limit(limit).all()
    return {"unit": "INR/quintal", "data_label": "SAMPLE_DEMO (actuals once real CSV imported)",
            "rows": [{"date": str(r.record_date), "market_id": r.market_id, "market": r.market.name,
                      "district": r.market.district.name, "variety": r.variety, "min_price": r.min_price,
                      "max_price": r.max_price, "modal_price": r.modal_price, "source": r.source} for r in rows]}

@app.get("/api/markets/arrivals")
def market_arrivals(market_id: int | None = None, days: int = Query(180, le=1095), db: Session = Depends(get_db)):
    since = date.today() - timedelta(days=days)
    q = db.query(MandiArrival).filter(MandiArrival.record_date >= since)
    if market_id: q = q.filter(MandiArrival.market_id == market_id)
    rows = q.order_by(MandiArrival.record_date).limit(5000).all()
    return {"unit": "tonnes/day", "data_label": "SAMPLE_DEMO",
            "rows": [{"date": str(r.record_date), "market_id": r.market_id, "market": r.market.name,
                      "arrival_quantity": r.arrival_quantity, "source": r.source} for r in rows]}

@app.get("/api/markets/compare")
def markets_compare(db: Session = Depends(get_db)):
    out = []
    for m in db.query(Market).all():
        prices = db.query(MandiPrice).filter_by(market_id=m.id).order_by(MandiPrice.record_date.desc()).limit(30).all()
        arr = db.query(MandiArrival).filter_by(market_id=m.id).order_by(MandiArrival.record_date.desc()).limit(14).all()
        fc = market_forecast(db, m.id, "prices", 14)
        latest = prices[0] if prices else None
        out.append({"market_id": m.id, "market": m.name, "district": m.district.name, "state": m.district.state.name,
                    "latest_modal_price": latest.modal_price if latest else None,
                    "latest_date": str(latest.record_date) if latest else None,
                    "avg_price_30d": round(statistics.mean(p.modal_price for p in prices), 0) if prices else None,
                    "avg_arrivals_14d_t": round(statistics.mean(a.arrival_quantity for a in arr), 1) if arr else None,
                    "forecast_price_14d_avg": fc.get("predicted_avg"), "forecast_change_pct": fc.get("change_vs_recent_pct"),
                    "unit": "INR/quintal", "source": "SAMPLE_DEMO"})
    return sorted(out, key=lambda x: -(x["latest_modal_price"] or 0))

# ---------- forecasts & risk ----------
@app.get("/api/forecasts/prices")
def forecast_prices(market_id: int, horizon: int = Query(14), db: Session = Depends(get_db)):
    if horizon not in (7, 14, 30): raise HTTPException(422, "horizon must be 7, 14 or 30")
    if not db.query(Market).get(market_id): raise HTTPException(404, "Market not found")
    hist = db.query(MandiPrice).filter_by(market_id=market_id).order_by(MandiPrice.record_date.desc()).limit(90).all()
    result = market_forecast(db, market_id, "prices", horizon)
    result["history"] = [{"date": str(r.record_date), "modal_price": r.modal_price} for r in reversed(hist)]
    result["disclaimer"] = "Forecast, not a guaranteed price. Based on labelled sample history until real data is imported."
    return result

@app.get("/api/forecasts/arrivals")
def forecast_arrivals(market_id: int, horizon: int = Query(14), db: Session = Depends(get_db)):
    if horizon not in (7, 14, 30): raise HTTPException(422, "horizon must be 7, 14 or 30")
    hist = db.query(MandiArrival).filter_by(market_id=market_id).order_by(MandiArrival.record_date.desc()).limit(90).all()
    result = market_forecast(db, market_id, "arrivals", horizon)
    result["history"] = [{"date": str(r.record_date), "arrival_quantity": r.arrival_quantity} for r in reversed(hist)]
    return result

@app.get("/api/forecasts/production")
def forecast_production(db: Session = Depends(get_db)):
    out = []
    for d in db.query(District).all():
        hist = db.query(ProductionHistory).filter_by(district_id=d.id).order_by(ProductionHistory.year).all()
        regs = (db.query(CropRegistration).join(Farm, CropRegistration.farm_id == Farm.id)
                .filter(Farm.district == d.name).all())
        baseline = round(statistics.mean(h.production_t for h in hist[-3:]), 0) if hist else None
        out.append({"district_id": d.id, "district": d.name, "state": d.state.name,
                    "historical_production_t": [{"year": h.year, "production_t": h.production_t,
                                                 "area_ha": h.cultivated_area_ha, "yield_t_ha": h.yield_t_ha} for h in hist],
                    "baseline_next_season_t": baseline,
                    "registered_area_ha": round(sum(r.area_hectares or 0 for r in regs), 2),
                    "registered_expected_production_t": round(sum(r.expected_production_t or 0 for r in regs), 1),
                    "registrations": len(regs), "model_version": "baseline-3yr-mean-v1",
                    "note": "Registered production is NOT extrapolated to the whole district; registration coverage is unknown/incomplete.",
                    "data_label": "SAMPLE_DEMO history + self-reported registrations"})
    return out

@app.get("/api/forecasts/districts")
def forecast_districts(db: Session = Depends(get_db)):
    return [district_risk(db, d) for d in db.query(District).all()]

@app.get("/api/risk/overview")
def risk_overview(db: Session = Depends(get_db)):
    risks = [district_risk(db, d) for d in db.query(District).all()]
    counts = defaultdict(int)
    for r in risks: counts[r["risk_level"]] += 1
    return {"counts": dict(counts), "districts": risks, "model_version": MODEL_VERSION,
            "thresholds": {"moderate": "forecast arrivals > historical seasonal p75",
                           "high": "forecast arrivals > seasonal p90 AND price forecast falling >2%"},
            "data_label": "predicted_from_sample"}

@app.get("/api/risk/districts")
def risk_districts(db: Session = Depends(get_db)): return forecast_districts(db)

@app.get("/api/risk/{district_id}")
def risk_one(district_id: int, db: Session = Depends(get_db)):
    d = db.query(District).get(district_id)
    if not d: raise HTTPException(404, "District not found")
    return district_risk(db, d)

@app.get("/api/alerts")
def alerts(db: Session = Depends(get_db)):
    rows = db.query(RiskAlert).filter_by(status="active").order_by(RiskAlert.supply_index.desc()).all()
    if not rows:  # regenerate on demand if seed predates alerts
        generate_alerts(db)
        rows = db.query(RiskAlert).filter_by(status="active").all()
    return [{"id": a.id, "district": a.district.name, "district_id": a.district_id, "crop": a.crop,
             "risk_level": a.risk_level, "supply_index": a.supply_index,
             "predicted_price_change_pct": a.predicted_price_change_pct, "reason": a.alert_reason,
             "forecast_period": a.forecast_period, "created_at": str(a.created_at), "data_label": "predicted_from_sample"}
            for a in rows]

# ---------- farmer ----------
@app.get("/api/farmer/dashboard")
def farmer_dashboard(user: User = Depends(require_role("farmer", "admin")), db: Session = Depends(get_db)):
    farms = db.query(Farm).filter_by(farmer_id=user.id).all()
    crops = db.query(CropRegistration).filter_by(farmer_id=user.id).all()
    district = db.query(District).filter_by(name=user.district).first()
    risk = district_risk(db, district) if district else None
    market = db.query(Market).filter_by(district_id=district.id).first() if district else db.query(Market).first()
    latest = (db.query(MandiPrice).filter_by(market_id=market.id)
              .order_by(MandiPrice.record_date.desc()).first()) if market else None
    weather = (db.query(WeatherRecord).filter_by(district_id=district.id)
               .order_by(WeatherRecord.observation_date.desc()).first()) if district else None
    return {"user": user_out(user), "farms": [farm_out(f) for f in farms],
            "crops": [crop_out(c) for c in crops], "regional_risk": risk,
            "local_market": {"id": market.id, "name": market.name} if market else None,
            "latest_price": {"modal_price": latest.modal_price, "date": str(latest.record_date),
                             "unit": "INR/quintal", "source": latest.source} if latest else None,
            "price_forecast": market_forecast(db, market.id, "prices", 14) if market else None,
            "weather": {"date": str(weather.observation_date), "rainfall_mm": weather.rainfall_mm,
                        "temperature_avg": weather.temperature_avg, "humidity": weather.humidity,
                        "source": weather.source} if weather else None,
            "alerts": alerts(db)[:5], "data_label": "SAMPLE_DEMO"}

@app.get("/api/farmer/forecast")
def farmer_forecast(market_id: int, horizon: int = 14, db: Session = Depends(get_db)):
    return forecast_prices(market_id, horizon, db)

@app.get("/api/farmer/notifications")
def notifications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.query(Notification).filter_by(user_id=user.id).order_by(Notification.id.desc()).all()
    return [{"id": n.id, "title": n.title, "message_en": n.message_en, "message_te": n.message_te,
             "channel": n.channel, "status": n.status, "created_at": str(n.created_at)} for n in rows]

@app.post("/api/farmer/notifications/{nid}/read")
def mark_read(nid: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    n = db.query(Notification).get(nid)
    if not n or n.user_id != user.id: raise HTTPException(404, "Notification not found")
    n.status = "read"; db.commit(); return {"id": nid, "status": "read"}

# ---------- officer ----------
@app.get("/api/officer/overview")
def officer_overview(user: User = Depends(require_role("officer", "admin")), db: Session = Depends(get_db)):
    risks = [district_risk(db, d) for d in db.query(District).all()]
    crops = db.query(CropRegistration).all()
    latest_price_date = db.query(func.max(MandiPrice.record_date)).scalar()
    return {"registered_farmers": db.query(User).filter_by(role="farmer").count(),
            "registered_farms": db.query(Farm).count(),
            "total_registered_area_ha": round(sum(c.area_hectares or 0 for c in crops), 2),
            "predicted_registered_production_t": round(sum(c.expected_production_t or 0 for c in crops), 1),
            "districts_elevated_risk": sum(1 for r in risks if r["risk_level"] in ("HIGH", "MODERATE")),
            "high_risk_districts": [r["district"] for r in risks if r["risk_level"] == "HIGH"],
            "upcoming_harvests": sorted([str(c.expected_harvest_date) for c in crops if c.expected_harvest_date])[:10],
            "mandi_data_latest_date": str(latest_price_date), "markets_covered": db.query(Market).count(),
            "forecast_generated_at": str(date.today()), "risks": risks, "data_label": "SAMPLE_DEMO + self-reported registrations"}

@app.get("/api/officer/districts")
def officer_districts(user: User = Depends(require_role("officer", "admin")), db: Session = Depends(get_db)):
    return forecast_production(db)

@app.get("/api/officer/harvest-calendar")
def harvest_calendar(user: User = Depends(require_role("officer", "admin")), db: Session = Depends(get_db)):
    by_month = defaultdict(lambda: {"registrations": 0, "area_ha": 0.0, "expected_production_t": 0.0, "districts": defaultdict(float)})
    for c in db.query(CropRegistration).all():
        if not c.expected_harvest_date: continue
        key = c.expected_harvest_date.strftime("%Y-%m")
        by_month[key]["registrations"] += 1
        by_month[key]["area_ha"] += c.area_hectares or 0
        by_month[key]["expected_production_t"] += c.expected_production_t or 0
        if c.farm: by_month[key]["districts"][c.farm.district] += c.expected_production_t or 0
    return [{"month": k, "registrations": v["registrations"], "area_ha": round(v["area_ha"], 2),
             "expected_production_t": round(v["expected_production_t"], 1),
             "by_district_t": {d: round(x, 1) for d, x in v["districts"].items()}}
            for k, v in sorted(by_month.items())]

@app.get("/api/officer/reports")
def officer_report(report: str = Query("risk"), format: str = Query("csv"),
                   user: User = Depends(require_role("officer", "admin")), db: Session = Depends(get_db)):
    if report == "risk":
        rows = [district_risk(db, d) for d in db.query(District).all()]
        lines = ["district,state,risk_level,supply_index,forecast_arrivals_t_day,seasonal_median_t_day,predicted_price_change_pct,registered_area_ha,data_label"]
        lines += [f"{r['district']},{r.get('state')},{r['risk_level']},{r.get('supply_index')},{r.get('forecast_arrivals_t_day')},{r.get('seasonal_median_t_day')},{r.get('predicted_price_change_pct')},{r.get('registered_area_ha')},SAMPLE_DEMO" for r in rows]
    elif report == "registrations":
        lines = ["district,registrations,area_ha,expected_production_t"]
        agg = defaultdict(lambda: [0, 0.0, 0.0])
        for c in db.query(CropRegistration).all():
            d = c.farm.district if c.farm else "unknown"
            agg[d][0] += 1; agg[d][1] += c.area_hectares or 0; agg[d][2] += c.expected_production_t or 0
        lines += [f"{d},{v[0]},{v[1]:.2f},{v[2]:.1f}" for d, v in sorted(agg.items())]
    elif report == "prices":
        lines = ["market,district,latest_modal_price_inr_quintal,avg_30d,forecast_14d_avg,forecast_change_pct,source"]
        lines += [f"\"{r['market']}\",{r['district']},{r['latest_modal_price']},{r['avg_price_30d']},{r['forecast_price_14d_avg']},{r['forecast_change_pct']},SAMPLE_DEMO" for r in markets_compare(db)]
    else:
        raise HTTPException(422, "report must be risk, registrations or prices")
    return PlainTextResponse("\n".join(lines), media_type="text/csv",
                             headers={"Content-Disposition": f"attachment; filename=cropcast-{report}-report.csv"})

# ---------- admin ----------
@app.get("/api/admin/users")
def admin_users(user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    return [user_out(u) for u in db.query(User).order_by(User.id).all()]

@app.post("/api/admin/users/{uid}/approve")
def approve_officer(uid: int, user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    u = db.query(User).get(uid)
    if not u: raise HTTPException(404, "User not found")
    u.verification_status = "approved"; db.commit(); audit(db, user.id, "approve_user", f"user={uid}")
    return user_out(u)

@app.post("/api/admin/users/{uid}/role")
def set_role(uid: int, body: dict, user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    if body.get("role") not in ("farmer", "officer", "admin"): raise HTTPException(422, "Invalid role")
    u = db.query(User).get(uid)
    if not u: raise HTTPException(404, "User not found")
    u.role = body["role"]; db.commit(); audit(db, user.id, "set_role", f"user={uid} role={body['role']}")
    return user_out(u)

@app.post("/api/admin/import")
async def admin_import(dataset_type: str = Form(...), source: str = Form("CSV_IMPORT"),
                       preview_only: bool = Form(False), file: UploadFile = File(...),
                       user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    content = await file.read()
    if len(content) > 10 * 1024 * 1024: raise HTTPException(413, "File too large (max 10 MB)")
    rows, errors = parse_csv(content, dataset_type)
    if rows is None:
        return {"rows_total": 0, "rows_imported": 0, "rows_rejected": 0, "rows_duplicate": 0,
                "errors": errors, "preview": [], "schemas": SCHEMAS}
    result = import_rows(db, dataset_type, rows, source, preview_only=preview_only)
    if not preview_only:
        db.add(DataImport(source=source, dataset_type=dataset_type, filename=file.filename,
                          rows_total=result["rows_total"], rows_imported=result["rows_imported"],
                          rows_rejected=result["rows_rejected"], rows_duplicate=result["rows_duplicate"],
                          errors_json=json.dumps(result["errors"][:50]), imported_by=user.id))
        db.commit(); audit(db, user.id, "csv_import", f"{dataset_type} {file.filename} imported={result['rows_imported']}")
        generate_alerts(db)
    return result

@app.get("/api/admin/imports")
def admin_imports(user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    return [{"id": i.id, "source": i.source, "dataset_type": i.dataset_type, "filename": i.filename,
             "rows_total": i.rows_total, "rows_imported": i.rows_imported, "rows_rejected": i.rows_rejected,
             "rows_duplicate": i.rows_duplicate, "created_at": str(i.created_at)}
            for i in db.query(DataImport).order_by(DataImport.id.desc()).all()]

@app.get("/api/admin/data-quality")
def data_quality(user: User = Depends(require_role("admin", "officer")), db: Session = Depends(get_db)):
    sources = db.query(MandiPrice.source, func.count(MandiPrice.id)).group_by(MandiPrice.source).all()
    return {"price_rows": db.query(MandiPrice).count(), "arrival_rows": db.query(MandiArrival).count(),
            "production_rows": db.query(ProductionHistory).count(), "weather_rows": db.query(WeatherRecord).count(),
            "markets": db.query(Market).count(), "districts": db.query(District).count(),
            "latest_price_date": str(db.query(func.max(MandiPrice.record_date)).scalar()),
            "earliest_price_date": str(db.query(func.min(MandiPrice.record_date)).scalar()),
            "price_sources": {s: c for s, c in sources},
            "farmer_registrations": db.query(CropRegistration).count(),
            "registration_coverage": "unknown/incomplete - do not extrapolate to district totals",
            "schemas": SCHEMAS, "data_label": "SAMPLE_DEMO until real imports replace it"}

@app.post("/api/admin/models/train")
def train_models(user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    from .services.training import train_all
    result = train_all(db)
    audit(db, user.id, "train_models", json.dumps(result)[:500])
    return result

@app.get("/api/admin/models")
def list_models(user: User = Depends(require_role("admin", "officer")), db: Session = Depends(get_db)):
    return [{"id": m.id, "model_name": m.model_name, "model_version": m.model_version, "algorithm": m.algorithm,
             "trained_at": str(m.trained_at), "dataset_version": m.dataset_version, "features": m.features,
             "metrics": json.loads(m.metrics_json or "{}"), "test_period": m.test_period,
             "is_active": m.is_active, "status": m.status}
            for m in db.query(ModelRun).order_by(ModelRun.id.desc()).all()]

@app.get("/api/admin/model-evaluation")
def model_evaluation(user: User = Depends(require_role("admin", "officer")), db: Session = Depends(get_db)):
    return {"serving_model": MODEL_VERSION, "runs": list_models(user, db),
            "note": "Metrics are on labelled SAMPLE_DEMO data with chronological splits; not real-world accuracy."}

@app.post("/api/admin/alerts/regenerate")
def regenerate_alerts(user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    created = generate_alerts(db)
    audit(db, user.id, "regenerate_alerts", f"{len(created)} elevated districts")
    return {"elevated_districts": len(created), "alerts": alerts(db)}

@app.post("/api/admin/weather/refresh")
def refresh_weather(days: int = Query(60, le=800),
                    user: User = Depends(require_role("admin")),
                    db: Session = Depends(get_db)):
    """Fetch REAL Open-Meteo daily weather (free, no key, CC BY 4.0) into
    weather_records labelled source='OPEN_METEO'. Never touches SAMPLE_DEMO."""
    from .data_sources.open_meteo import (ATTRIBUTION, default_range,
                                          fetch_all_districts,
                                          import_weather_rows)
    start, end = default_range(days)
    try:
        rows, _raw, provenance = fetch_all_districts(start, end)
    except Exception as e:
        raise HTTPException(502, f"Open-Meteo fetch failed: {e}")
    result = import_weather_rows(db, rows)
    audit(db, user.id, "weather_refresh_open_meteo", json.dumps(result))
    return {**result, "range": [str(start), str(end)],
            "attribution": ATTRIBUTION, "provenance": provenance}

@app.get("/api/admin/audit-logs")
def audit_logs(user: User = Depends(require_role("admin")), db: Session = Depends(get_db)):
    return [{"id": a.id, "actor_id": a.actor_id, "action": a.action, "details": a.details,
             "created_at": str(a.created_at)} for a in db.query(AuditLog).order_by(AuditLog.id.desc()).limit(100).all()]
