#!/usr/bin/env python3
"""Fetch REAL mandi prices from data.gov.in (AGMARKNET) once Charan has a
free API key. Without DATA_GOV_IN_API_KEY this exits with instructions —
it never fabricates prices.

  DATA_GOV_IN_API_KEY=... backend/.venv/bin/python scripts/fetch_mandi_prices.py
Writes ml/datasets/processed/mandi_prices_data_gov_in.csv (import via admin
CSV import, dataset_type=mandi_prices, source=DATA_GOV_IN_AGMARKNET).
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.data_sources.data_gov_in import (  # noqa: E402
    ATTRIBUTION, MissingApiKey, fetch_prices, record_to_import_row)

STATES = ["Telangana", "Andhra Pradesh"]


def main():
    rows = []
    try:
        for state in STATES:
            offset = 0
            while True:
                records, _payload = fetch_prices(state=state, limit=1000,
                                                 offset=offset)
                rows += [record_to_import_row(r) for r in records]
                if len(records) < 1000:
                    break
                offset += 1000
    except MissingApiKey as e:
        print(e)
        return 2
    out = ROOT / "ml" / "datasets" / "processed" / "mandi_prices_data_gov_in.csv"
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()) if rows else
                                ["market", "date", "modal_price"])
        writer.writeheader()
        writer.writerows(rows)
    print(f"Wrote {len(rows)} rows to {out}\n{ATTRIBUTION}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
