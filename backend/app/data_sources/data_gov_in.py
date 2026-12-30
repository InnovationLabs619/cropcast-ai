"""data.gov.in AGMARKNET daily mandi prices — REAL source, free API key required.

Dataset: "Current Daily Price of Various Commodities from Various Markets
(Mandi)", resource 9ef84268-d588-465a-a308-a864a43d0070, Government Open Data
License – India (GODL-India, attribution required).

Verified 2026-12-30: calling the API without a key returns HTTP 400
{"error": "Authorization field missing"}. There is no official keyless CSV
endpoint. To enable:
  1. Register free at https://www.data.gov.in/
  2. My Account -> generate/copy your API key
  3. Set DATA_GOV_IN_API_KEY in the backend environment (never in frontend/git)
  4. Run scripts/fetch_mandi_prices.py

Note: this resource carries prices (min/max/modal, INR/quintal), NOT arrival
quantities. Arrivals still need AGMARKNET reports / CSV import.
"""
import os
from datetime import datetime

import httpx

SOURCE = "DATA_GOV_IN_AGMARKNET"
DATASETS = ["mandi_prices"]
RESOURCE_ID = "9ef84268-d588-465a-a308-a864a43d0070"
API_URL = f"https://api.data.gov.in/resource/{RESOURCE_ID}"
LICENCE = "Government Open Data License – India (GODL-India)"
ATTRIBUTION = "Mandi price data: AGMARKNET via data.gov.in (GODL-India)"


class MissingApiKey(RuntimeError):
    pass


def api_key():
    key = os.getenv("DATA_GOV_IN_API_KEY") or os.getenv("AGMARKNET_API_KEY")
    if not key:
        raise MissingApiKey(
            "DATA_GOV_IN_API_KEY is not set. Register free at "
            "https://www.data.gov.in/, generate a key under My Account, and "
            "set it in the backend environment. Until then mandi prices stay "
            "SAMPLE_DEMO / CSV import — no prices are fabricated.")
    return key


def fetch_prices(state=None, commodity="Tomato", limit=1000, offset=0):
    """Fetch one page of records. Filter syntax per data.gov.in docs:
    filters[state]=..., filters[commodity]=... (verify with a live key)."""
    params = {"api-key": api_key(), "format": "json",
              "limit": limit, "offset": offset}
    if state:
        params["filters[state]"] = state
    if commodity:
        params["filters[commodity]"] = commodity
    proxy = os.getenv("HTTPS_PROXY") or os.getenv("https_proxy")
    kwargs = {"timeout": 60, "trust_env": False}
    if proxy:
        kwargs["proxy"] = proxy
    if os.getenv("SSL_CERT_FILE"):
        kwargs["verify"] = os.environ["SSL_CERT_FILE"]
    with httpx.Client(**kwargs) as client:
        resp = client.get(API_URL, params=params)
    resp.raise_for_status()
    payload = resp.json()
    return payload.get("records", []), payload


def record_to_import_row(record):
    """Map an API record to the mandi_prices CSV-import schema."""
    raw_date = record.get("arrival_date") or record.get("date") or ""
    parsed = None
    for fmt in ("%d/%m/%Y", "%Y-%m-%d", "%d-%m-%Y"):
        try:
            parsed = datetime.strptime(str(raw_date).strip(), fmt).date()
            break
        except ValueError:
            continue
    return {
        "market": record.get("market", ""),
        "district": record.get("district", ""),
        "state": record.get("state", ""),
        "date": str(parsed) if parsed else str(raw_date),
        "commodity": record.get("commodity", "Tomato"),
        "variety": record.get("variety", ""),
        "min_price": record.get("min_price"),
        "max_price": record.get("max_price"),
        "modal_price": record.get("modal_price"),
        "price_unit": "INR/quintal",
        "source": SOURCE,
    }
