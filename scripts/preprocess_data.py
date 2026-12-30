#!/usr/bin/env python3
"""Data-quality summary + outlier scan over stored mandi prices."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
os.chdir(os.path.join(os.path.dirname(__file__), "..", "backend"))
from app.database.db import Base, engine, SessionLocal
from app.services.seed import seed
from app.models.models import MandiPrice, Market
from app.services.preprocessing import flag_outliers
Base.metadata.create_all(engine); db = SessionLocal(); seed(db)
for m in db.query(Market).all():
    vals = [r.modal_price for r in db.query(MandiPrice).filter_by(market_id=m.id).order_by(MandiPrice.record_date).all()]
    print(f"{m.name:36s} rows={len(vals)} outliers={sum(flag_outliers(vals))} min={min(vals):.0f} max={max(vals):.0f}")
