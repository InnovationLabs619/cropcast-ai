#!/usr/bin/env python3
"""Fetch REAL daily weather from Open-Meteo (free, no key, CC BY 4.0) for the
12 CROPCAST districts. Writes ml/datasets/raw/open_meteo/*.json +
ml/datasets/processed/weather_open_meteo_daily.csv + provenance.json.

Usage:
  backend/.venv/bin/python scripts/fetch_weather.py [--days 730]
  backend/.venv/bin/python scripts/fetch_weather.py --start 2025-01-01 --end 2026-12-27
  ... --import-db   also insert into weather_records (source='OPEN_METEO');
                    respects DATABASE_URL env, defaults to local SQLite.
"""
import argparse
import os
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.data_sources.open_meteo import (  # noqa: E402
    ATTRIBUTION, default_range, fetch_all_districts, import_weather_rows,
    save_dataset)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--days", type=int, default=730)
    parser.add_argument("--start")
    parser.add_argument("--end")
    parser.add_argument("--import-db", action="store_true",
                        help="also insert rows into weather_records")
    args = parser.parse_args()

    if args.start and args.end:
        start, end = date.fromisoformat(args.start), date.fromisoformat(args.end)
    else:
        start, end = default_range(args.days)

    print(f"Fetching Open-Meteo daily weather {start}..{end} for 12 districts…")
    rows, raw, provenance = fetch_all_districts(start, end)
    result = save_dataset(rows, raw, provenance, ROOT / "ml" / "datasets")
    dates = sorted(r["date"] for r in rows)
    print(f"Rows: {result['rows']}  range: {dates[0]}..{dates[-1]}")
    print(f"CSV: {result['csv']}\nProvenance: {result['provenance']}")
    print(ATTRIBUTION)

    if args.import_db:
        os.environ.setdefault(
            "DATABASE_URL", f"sqlite:///{ROOT / 'backend' / 'cropcast_local.db'}")
        from app.database.db import Base, SessionLocal, engine
        from app.services.seed import seed
        Base.metadata.create_all(engine)
        db = SessionLocal()
        seed(db)
        print("DB import:", import_weather_rows(db, rows))
        db.close()


if __name__ == "__main__":
    main()
