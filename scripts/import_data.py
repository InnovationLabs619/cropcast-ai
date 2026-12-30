#!/usr/bin/env python3
"""CLI CSV import: python scripts/import_data.py mandi_prices AGMARKNET_CSV file.csv"""
import os, sys, json
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
os.chdir(os.path.join(os.path.dirname(__file__), "..", "backend"))
from app.database.db import Base, engine, SessionLocal
from app.services.seed import seed
from app.data_sources.base import parse_csv, import_rows
if len(sys.argv) != 4: sys.exit(__doc__)
dataset_type, source, path = sys.argv[1:4]
Base.metadata.create_all(engine); db = SessionLocal(); seed(db)
rows, errors = parse_csv(open(path, "rb").read(), dataset_type)
if rows is None: sys.exit(json.dumps(errors, indent=2))
print(json.dumps(import_rows(db, dataset_type, rows, source), indent=2))
