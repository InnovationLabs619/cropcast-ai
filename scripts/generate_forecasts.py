#!/usr/bin/env python3
"""Print current district risk + regenerate alerts/notifications."""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
os.chdir(os.path.join(os.path.dirname(__file__), "..", "backend"))
from app.database.db import Base, engine, SessionLocal
from app.services.seed import seed
from app.main import generate_alerts
from app.models.models import District
from app.services.forecast import district_risk
Base.metadata.create_all(engine); db = SessionLocal(); seed(db)
for d in db.query(District).all():
    r = district_risk(db, d)
    print(f"{r['district']:16s} {r['risk_level']:9s} supply_index={r.get('supply_index')} price_change={r.get('predicted_price_change_pct')}%")
print("Elevated alerts regenerated:", len(generate_alerts(db)))
