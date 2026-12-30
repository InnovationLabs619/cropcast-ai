"""Open-Meteo weather ingestion — REAL data, free, no API key required.

Source: Open-Meteo Historical Weather API (archive-api.open-meteo.com),
ERA5-based reanalysis. Licence: CC BY 4.0 — attribution required:
"Weather data by Open-Meteo.com (CC BY 4.0)".
Free for non-commercial use; commercial use needs an Open-Meteo subscription.

Rows are labelled source='OPEN_METEO' everywhere and are never mixed silently
with SAMPLE_DEMO weather. Refresh via scripts/fetch_weather.py, or import the
processed CSV through the admin CSV import (dataset_type=weather).
"""
import csv
import io
import json
import os
from datetime import date, timedelta
from pathlib import Path

import httpx

SOURCE = "OPEN_METEO"
DATASETS = ["weather"]
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"
DAILY_VARS = ["temperature_2m_max", "temperature_2m_min", "temperature_2m_mean",
              "precipitation_sum", "relative_humidity_2m_mean"]
ATTRIBUTION = "Weather data by Open-Meteo.com (CC BY 4.0)"
LICENCE = "CC BY 4.0"


def district_coordinates():
    """(state, district, lat, lon) for the 12 CROPCAST districts."""
    from ..services.seed import DISTRICTS
    return [(state, name, lat, lon)
            for state, _code, ds in DISTRICTS for name, lat, lon in ds]


def fetch_daily(latitude, longitude, start: date, end: date, timeout=60):
    """Fetch daily weather for one coordinate. Returns (rows, raw_json).

    Archive data lags real time by a few days; null values are dropped and
    reported by the caller, never invented.
    """
    params = {"latitude": latitude, "longitude": longitude,
              "start_date": str(start), "end_date": str(end),
              "daily": ",".join(DAILY_VARS), "timezone": "Asia/Kolkata"}
    # Some environments export a NO_PROXY value httpx cannot parse; use the
    # proxy explicitly when present instead of trusting env parsing.
    proxy = os.getenv("HTTPS_PROXY") or os.getenv("https_proxy")
    client_kwargs = {"timeout": timeout, "trust_env": False}
    if os.getenv("SSL_CERT_FILE"):
        client_kwargs["verify"] = os.environ["SSL_CERT_FILE"]
    if proxy:
        client_kwargs["proxy"] = proxy
    with httpx.Client(**client_kwargs) as client:
        resp = client.get(ARCHIVE_URL, params=params)
    resp.raise_for_status()
    raw = resp.json()
    daily = raw.get("daily", {})
    rows = []
    for i, day in enumerate(daily.get("time", [])):
        def val(var):
            series = daily.get(var) or []
            return series[i] if i < len(series) else None
        rows.append({
            "date": day,
            "temperature_max": val("temperature_2m_max"),
            "temperature_min": val("temperature_2m_min"),
            "temperature_avg": val("temperature_2m_mean"),
            "rainfall_mm": val("precipitation_sum"),
            "humidity": val("relative_humidity_2m_mean"),
        })
    return rows, raw


def fetch_all_districts(start: date, end: date):
    """Fetch every district. Returns (rows, raw_by_district, provenance)."""
    all_rows, raw_by_district = [], {}
    for state, district, lat, lon in district_coordinates():
        rows, raw = fetch_daily(lat, lon, start, end)
        raw_by_district[district] = raw
        for r in rows:
            if r["temperature_avg"] is None and r["rainfall_mm"] is None:
                continue  # archive lag / missing day — skip, never fabricate
            all_rows.append({"state": state, "district": district,
                             "latitude": lat, "longitude": lon, **r,
                             "source": SOURCE})
    provenance = {
        "source": SOURCE,
        "provider": "Open-Meteo Historical Weather API (ERA5 reanalysis)",
        "endpoint": ARCHIVE_URL,
        "daily_variables": DAILY_VARS,
        "timezone": "Asia/Kolkata",
        "licence": LICENCE,
        "attribution": ATTRIBUTION,
        "fetched_on": str(date.today()),
        "requested_range": [str(start), str(end)],
        "districts": [d for _s, d, _lat, _lon in district_coordinates()],
        "rows": len(all_rows),
        "note": "Real reanalysis weather at approximate district HQ coordinates. "
                "Not IMD station observations.",
    }
    return all_rows, raw_by_district, provenance


PROCESSED_FIELDS = ["district", "state", "date", "rainfall_mm", "temperature_min",
                    "temperature_max", "temperature_avg", "humidity", "source"]


def rows_to_csv(rows) -> str:
    buf = io.StringIO()
    writer = csv.DictWriter(buf, fieldnames=PROCESSED_FIELDS, extrasaction="ignore")
    writer.writeheader()
    writer.writerows(rows)
    return buf.getvalue()


def save_dataset(rows, raw_by_district, provenance, datasets_dir: Path):
    """Write raw JSON per district + processed CSV + provenance. Returns paths."""
    raw_dir = datasets_dir / "raw" / "open_meteo"
    processed_dir = datasets_dir / "processed"
    raw_dir.mkdir(parents=True, exist_ok=True)
    processed_dir.mkdir(parents=True, exist_ok=True)
    for district, raw in raw_by_district.items():
        slug = district.lower().replace(" ", "_")
        (raw_dir / f"{slug}.json").write_text(json.dumps(raw))
    csv_path = processed_dir / "weather_open_meteo_daily.csv"
    csv_path.write_text(rows_to_csv(rows))
    prov_path = raw_dir / "provenance.json"
    prov_path.write_text(json.dumps(provenance, indent=2))
    return {"csv": str(csv_path), "provenance": str(prov_path),
            "raw_dir": str(raw_dir), "rows": len(rows)}


def load_processed_csv(path: Path):
    """Load processed weather CSV -> {(district, date): row dict}."""
    out = {}
    if not path.exists():
        return out
    with path.open(newline="") as f:
        for r in csv.DictReader(f):
            try:
                d = date.fromisoformat(r["date"])
            except (KeyError, ValueError):
                continue
            def num(key):
                try:
                    return float(r[key]) if r.get(key) not in ("", None) else None
                except ValueError:
                    return None
            out[(r["district"], d)] = {
                "rainfall_mm": num("rainfall_mm"),
                "temperature_min": num("temperature_min"),
                "temperature_max": num("temperature_max"),
                "temperature_avg": num("temperature_avg"),
                "humidity": num("humidity"),
                "source": r.get("source") or SOURCE,
            }
    return out


def import_weather_rows(db, rows, source=SOURCE):
    """Insert weather rows into weather_records, deduped on
    (district, date, source). Returns counts; never overwrites existing rows."""
    from ..models.models import District, WeatherRecord
    districts = {d.name: d for d in db.query(District).all()}
    existing = {(w.district_id, w.observation_date)
                for w in db.query(WeatherRecord).filter_by(source=source).all()}
    imported = duplicates = unmapped = 0
    for r in rows:
        district = districts.get(r["district"])
        if district is None:
            unmapped += 1
            continue
        d = r["date"] if isinstance(r["date"], date) else date.fromisoformat(str(r["date"]))
        if (district.id, d) in existing:
            duplicates += 1
            continue
        db.add(WeatherRecord(
            district_id=district.id, observation_date=d,
            rainfall_mm=r.get("rainfall_mm"),
            temperature_min=r.get("temperature_min"),
            temperature_max=r.get("temperature_max"),
            temperature_avg=r.get("temperature_avg"),
            humidity=r.get("humidity"), source=source))
        existing.add((district.id, d))
        imported += 1
    db.commit()
    return {"imported": imported, "duplicates": duplicates, "unmapped": unmapped,
            "source": source}


def default_range(days=730):
    """Range aligned with the SAMPLE_DEMO seed window, minus archive lag."""
    end = date.today() - timedelta(days=3)
    return end - timedelta(days=days - 1), end
