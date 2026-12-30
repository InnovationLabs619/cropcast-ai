"""Reusable preprocessing: units, dates, names, outliers."""
from datetime import datetime

ACRE_TO_HA = 0.404686
def to_hectares(area, unit):
    if area is None: return None
    return area * ACRE_TO_HA if (unit or "acre").lower().startswith("acre") else area
def quintal_to_kg_price(price_per_quintal): return price_per_quintal / 100.0 if price_per_quintal else None
def parse_date(s):
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y", "%d %b %Y"):
        try: return datetime.strptime(str(s).strip(), fmt).date()
        except ValueError: continue
    return None
def normalize_name(s): return " ".join(str(s or "").strip().lower().split())
def flag_outliers(values, k=3.0):
    if len(values) < 8: return [False]*len(values)
    s = sorted(values); q1, q3 = s[len(s)//4], s[3*len(s)//4]; iqr = q3-q1
    return [v < q1-k*iqr or v > q3+k*iqr for v in values]
