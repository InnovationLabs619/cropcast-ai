"""CSV ingestion core: validation, dedupe, provenance, error reporting.
Invalid rows are never silently discarded - they are returned in `errors`."""
import csv, io
from ..services.preprocessing import parse_date, normalize_name
from ..models.models import Market, District, MandiPrice, MandiArrival, ProductionHistory, WeatherRecord

SCHEMAS = {
  "mandi_prices": {"required": ["market","date","modal_price"], "optional": ["min_price","max_price","variety","price_unit","commodity"]},
  "mandi_arrivals": {"required": ["market","date","arrival_quantity"], "optional": ["arrival_unit","commodity"]},
  "production_history": {"required": ["district","year","cultivated_area_ha","production_t"], "optional": ["season","yield_t_ha","crop"]},
  "weather": {"required": ["district","date"], "optional": ["rainfall_mm","temperature_min","temperature_max","temperature_avg","humidity"]},
}

def parse_csv(content: bytes, dataset_type: str):
    if dataset_type not in SCHEMAS:
        return None, [{"row": 0, "error": f"Unknown dataset_type '{dataset_type}'. Expected one of {list(SCHEMAS)}"}]
    text = content.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        return None, [{"row": 0, "error": "Empty CSV or missing header row"}]
    headers = [normalize_name(h).replace(" ", "_") for h in reader.fieldnames]
    missing = [c for c in SCHEMAS[dataset_type]["required"] if c not in headers]
    if missing:
        return None, [{"row": 0, "error": f"Missing required columns: {missing}. Found: {headers}"}]
    rows = []
    for i, raw in enumerate(reader, start=2):
        rows.append((i, {normalize_name(k).replace(" ", "_"): (v.strip() if isinstance(v, str) else v) for k, v in raw.items() if k}))
    return rows, []

def _f(v):
    try: return float(str(v).replace(",", ""))
    except (TypeError, ValueError): return None

def import_rows(db, dataset_type, rows, source, preview_only=False):
    markets = {normalize_name(m.name): m for m in db.query(Market).all()}
    # also allow matching by first word / contained name
    districts = {normalize_name(d.name): d for d in db.query(District).all()}
    imported = duplicates = 0; errors = []; preview = []
    seen = set()
    def find_market(name):
        n = normalize_name(name)
        if n in markets: return markets[n]
        for k, m in markets.items():
            if n in k or k.split(",")[0] in n: return m
        return None
    for lineno, r in rows:
        try:
            if dataset_type in ("mandi_prices", "mandi_arrivals"):
                market = find_market(r.get("market", ""))
                if not market: raise ValueError(f"Unmapped market '{r.get('market')}'")
                d = parse_date(r.get("date", ""))
                if not d: raise ValueError(f"Invalid date '{r.get('date')}' (use YYYY-MM-DD)")
                key = (dataset_type, market.id, str(d))
                if key in seen: duplicates += 1; errors.append({"row": lineno, "error": "Duplicate row in file (same market+date)"}); continue
                seen.add(key)
                if dataset_type == "mandi_prices":
                    modal = _f(r.get("modal_price"))
                    if modal is None or modal <= 0: raise ValueError("modal_price must be a positive number")
                    unit = r.get("price_unit") or "INR/quintal"
                    if "kg" in unit.lower(): modal *= 100; unit = "INR/quintal (converted from INR/kg)"
                    exists = db.query(MandiPrice).filter_by(market_id=market.id, record_date=d, source=source).first()
                    if exists: duplicates += 1; errors.append({"row": lineno, "error": "Already imported (duplicate market+date+source)"}); continue
                    obj = MandiPrice(market_id=market.id, record_date=d, modal_price=modal,
                                     min_price=_f(r.get("min_price")), max_price=_f(r.get("max_price")),
                                     variety=r.get("variety") or "Desi", price_unit=unit, source=source,
                                     commodity=r.get("commodity") or "Tomato")
                else:
                    qty = _f(r.get("arrival_quantity"))
                    if qty is None or qty < 0: raise ValueError("arrival_quantity must be a non-negative number")
                    unit = r.get("arrival_unit") or "tonnes"
                    if "quintal" in unit.lower(): qty = qty / 10.0; unit = "tonnes (converted from quintals)"
                    exists = db.query(MandiArrival).filter_by(market_id=market.id, record_date=d, source=source).first()
                    if exists: duplicates += 1; errors.append({"row": lineno, "error": "Already imported (duplicate market+date+source)"}); continue
                    obj = MandiArrival(market_id=market.id, record_date=d, arrival_quantity=qty, arrival_unit=unit, source=source)
            elif dataset_type == "production_history":
                dist = districts.get(normalize_name(r.get("district", "")))
                if not dist: raise ValueError(f"Unmapped district '{r.get('district')}'")
                year = int(float(r["year"])); area = _f(r["cultivated_area_ha"]); prod = _f(r["production_t"])
                if area is None or prod is None: raise ValueError("cultivated_area_ha/production_t must be numeric")
                obj = ProductionHistory(state_id=dist.state_id, district_id=dist.id, year=year,
                                        season=r.get("season") or "Rabi", cultivated_area_ha=area, production_t=prod,
                                        yield_t_ha=_f(r.get("yield_t_ha")) or (round(prod/area,2) if area else None), source=source)
            else:  # weather
                dist = districts.get(normalize_name(r.get("district", "")))
                if not dist: raise ValueError(f"Unmapped district '{r.get('district')}'")
                d = parse_date(r.get("date", ""))
                if not d: raise ValueError(f"Invalid date '{r.get('date')}'")
                obj = WeatherRecord(district_id=dist.id, observation_date=d, rainfall_mm=_f(r.get("rainfall_mm")),
                                    temperature_min=_f(r.get("temperature_min")), temperature_max=_f(r.get("temperature_max")),
                                    temperature_avg=_f(r.get("temperature_avg")), humidity=_f(r.get("humidity")), source=source)
            if len(preview) < 10: preview.append({k: str(v) for k, v in r.items()})
            if not preview_only:
                db.add(obj)
            imported += 1
        except Exception as e:
            errors.append({"row": lineno, "error": str(e)})
    if not preview_only:
        db.commit()
    else:
        db.rollback()
    return {"rows_total": len(rows), "rows_imported": imported, "rows_duplicate": duplicates,
            "rows_rejected": len([e for e in errors if "Duplicate" not in e["error"] and "Already" not in e["error"]]),
            "errors": errors[:100], "preview": preview, "source": source, "dataset_type": dataset_type,
            "preview_only": preview_only}
