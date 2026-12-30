import io, os, sys
os.environ["DATABASE_URL"] = "sqlite:///./test_cropcast.db"
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pytest
from fastapi.testclient import TestClient

@pytest.fixture(scope="module")
def client():
    if os.path.exists("test_cropcast.db"): os.remove("test_cropcast.db")
    from app.main import app
    with TestClient(app) as c:
        yield c

def login(c, email, pw):
    r = c.post("/api/auth/login", json={"email": email, "password": pw})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['token']}"}

def test_health_and_seed(client):
    r = client.get("/api/health").json()
    assert r["status"] == "ok" and r["markets"] >= 10 and r["price_rows"] > 5000
    assert r["data_label"] == "SAMPLE_DEMO"

def test_auth_and_unauthorized(client):
    assert client.post("/api/auth/login", json={"email": "farmer@cropcast.demo", "password": "wrong"}).status_code == 401
    assert client.get("/api/farmer/dashboard").status_code == 401
    farmer = login(client, "farmer@cropcast.demo", "farmer123")
    assert client.get("/api/officer/overview", headers=farmer).status_code == 403
    assert client.get("/api/admin/users", headers=farmer).status_code == 403

def test_officer_pending_until_approved(client):
    r = client.post("/api/auth/register", json={"full_name": "New Officer", "email": "new-officer@test.in",
                    "password": "secret123", "role": "officer", "district": "Warangal"})
    assert r.status_code == 200 and r.json()["user"]["verification_status"] == "pending"
    h = {"Authorization": f"Bearer {r.json()['token']}"}
    assert client.get("/api/officer/overview", headers=h).status_code == 403
    admin = login(client, "admin@cropcast.demo", "admin123")
    uid = r.json()["user"]["id"]
    assert client.post(f"/api/admin/users/{uid}/approve", headers=admin).status_code == 200
    assert client.get("/api/officer/overview", headers=h).status_code == 200

def test_farm_crop_crud_and_ownership(client):
    farmer = login(client, "farmer@cropcast.demo", "farmer123")
    r = client.post("/api/farms", headers=farmer, json={"name": "Test Farm", "district": "Vikarabad",
                    "state": "Telangana", "land_area": 4, "area_unit": "acre"})
    assert r.status_code == 200; farm_id = r.json()["id"]
    r = client.post("/api/crops/registrations", headers=farmer, json={
        "farm_id": farm_id, "variety": "Arka Rakshak", "cultivated_area": 2, "area_unit": "acre",
        "sowing_date": "2026-11-01", "expected_harvest_date": "2027-02-01", "estimated_yield_t_ha": 25})
    assert r.status_code == 200
    crop = r.json()
    assert abs(crop["area_hectares"] - 0.809) < 0.01
    assert abs(crop["expected_production_t"] - crop["area_hectares"] * 25) < 0.1  # area_ha x yield
    # another farmer cannot touch it
    r2 = client.post("/api/auth/register", json={"full_name": "Other", "email": "other@test.in",
                     "password": "secret123", "role": "farmer"})
    other = {"Authorization": f"Bearer {r2.json()['token']}"}
    assert client.delete(f"/api/farms/{farm_id}", headers=other).status_code == 403
    assert client.delete(f"/api/crops/registrations/{crop['id']}", headers=other).status_code == 403
    assert client.delete(f"/api/crops/registrations/{crop['id']}", headers=farmer).status_code == 200
    assert client.delete(f"/api/farms/{farm_id}", headers=farmer).status_code == 200

def test_forecast_and_risk_shape(client):
    r = client.get("/api/forecasts/prices", params={"market_id": 1, "horizon": 14}).json()
    assert len(r["points"]) == 14 and r["model_version"] and r["history"]
    assert all(p["lower"] <= p["predicted"] <= p["upper"] for p in r["points"])
    assert client.get("/api/forecasts/prices", params={"market_id": 1, "horizon": 9}).status_code == 422
    risk = client.get("/api/risk/overview").json()
    assert sum(risk["counts"].values()) == 12
    assert any(d["risk_level"] in ("HIGH", "MODERATE") for d in risk["districts"])
    high = [d for d in risk["districts"] if d["risk_level"] == "HIGH"]
    for d in high:  # HIGH requires falling price forecast
        assert d["predicted_price_change_pct"] < -2 and d["supply_index"] > 100

def test_csv_import_valid_invalid_duplicate_missing(client):
    admin = login(client, "admin@cropcast.demo", "admin123")
    good = "market,date,modal_price,min_price,max_price\n\"Bowenpally Market, Hyderabad\",2027-01-05,1500,1200,1800\n"
    r = client.post("/api/admin/import", headers=admin, data={"dataset_type": "mandi_prices", "source": "TEST_CSV"},
                    files={"file": ("prices.csv", io.BytesIO(good.encode()), "text/csv")}).json()
    assert r["rows_imported"] == 1 and r["rows_rejected"] == 0
    r = client.post("/api/admin/import", headers=admin, data={"dataset_type": "mandi_prices", "source": "TEST_CSV"},
                    files={"file": ("prices.csv", io.BytesIO(good.encode()), "text/csv")}).json()
    assert r["rows_duplicate"] == 1 and r["rows_imported"] == 0  # duplicate detected, reported
    bad = "market,date,modal_price\nNo Such Market,2027-01-05,1500\n\"Bowenpally Market, Hyderabad\",not-a-date,1500\n\"Bowenpally Market, Hyderabad\",2027-01-06,-5\n"
    r = client.post("/api/admin/import", headers=admin, data={"dataset_type": "mandi_prices", "source": "TEST_CSV"},
                    files={"file": ("bad.csv", io.BytesIO(bad.encode()), "text/csv")}).json()
    assert r["rows_imported"] == 0 and len(r["errors"]) == 3  # nothing silently discarded
    missing = "market,date\nX,2027-01-05\n"
    r = client.post("/api/admin/import", headers=admin, data={"dataset_type": "mandi_prices"},
                    files={"file": ("m.csv", io.BytesIO(missing.encode()), "text/csv")}).json()
    assert "Missing required columns" in r["errors"][0]["error"]

def test_risk_engine_units():
    from app.services.forecast import forecast_series
    from datetime import date, timedelta
    assert forecast_series([(date(2026,1,1), 100.0)] * 5, 7) is None  # insufficient data
    series = [(date(2025,1,1) + timedelta(days=i), 100 + i * 0.1) for i in range(400)]
    fc = forecast_series(series, 7)
    assert len(fc["points"]) == 7 and fc["points"][0]["predicted"] > 130

def test_officer_report_csv(client):
    officer = login(client, "officer@cropcast.demo", "officer123")
    r = client.get("/api/officer/reports", params={"report": "risk"}, headers=officer)
    assert r.status_code == 200 and "risk_level" in r.text and "SAMPLE_DEMO" in r.text
