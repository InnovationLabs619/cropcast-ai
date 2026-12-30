"""RAG retrieval, dataset registry integrity, model artifact loading."""
import json
import os
import sys
from pathlib import Path

os.environ.setdefault("DATABASE_URL", "sqlite:///./test_cropcast.db")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from fastapi.testclient import TestClient

ROOT = Path(__file__).resolve().parents[2]


@pytest.fixture(scope="module")
def client():
    from app.main import app
    with TestClient(app) as c:
        yield c


def test_rag_ask_returns_relevant_doc_with_citations(client):
    r = client.post("/api/rag/ask", json={
        "question": "What should I do if tomato glut risk is HIGH?",
        "language": "en"})
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["mode"] in ("extractive", "llm")
    assert body["citations"], "answer must carry citations"
    assert body["retrieved_chunks"]
    titles = " ".join(c["doc_title"] for c in body["citations"]).lower()
    assert "glut" in titles or "methodology" in titles
    assert "not" in body["disclaimer"].lower()
    assert body["answer"]


def test_rag_ask_schemes_and_telugu(client):
    r = client.post("/api/rag/ask", json={
        "question": "What is PMFBY crop insurance and who is it for?",
        "language": "en"}).json()
    assert any("scheme" in c["doc_title"].lower() for c in r["citations"])
    r = client.post("/api/rag/ask", json={
        "question": "గ్లట్ రిస్క్ ఎక్కువగా ఉంటే ఏమి చేయాలి?",
        "language": "te"}).json()
    assert r["citations"]
    assert any(c["language"] == "te" for c in r["citations"])


def test_rag_docs_listing(client):
    body = client.get("/api/rag/docs").json()
    assert len(body["documents"]) >= 7
    assert body["chunks"] >= 40
    assert all(d["source"] for d in body["documents"])


def test_dataset_registry_integrity():
    registry = json.loads((ROOT / "ml/datasets/registry.json").read_text())
    statuses = {"integrated-real", "sample-only", "needs-key", "manual-csv"}
    ids = set()
    for ds in registry["datasets"]:
        assert ds["status"] in statuses, ds
        assert ds["label_in_db_ui"] and ds["source"] and ds["licence"]
        ids.add(ds["id"])
        if ds["status"] == "integrated-real" and ds["id"] == "weather_open_meteo":
            assert ds["rows"] > 8000
            csv_path = ROOT / "ml/datasets/processed/weather_open_meteo_daily.csv"
            assert csv_path.exists()
            lines = csv_path.read_text().count("\n") - 1
            assert lines == ds["rows"]
    assert {"weather_open_meteo", "mandi_prices_data_gov_in",
            "mandi_prices_sample"} <= ids
    # needs-key datasets must say exactly how to get access
    for ds in registry["datasets"]:
        if ds["status"] == "needs-key":
            assert "key" in ds["access"].lower()


def test_model_artifact_loading_and_metadata():
    from app.services.model_store import load_artifact, serving_info
    for kind in ("price", "arrivals"):
        model, metadata = load_artifact(kind)
        assert metadata is not None, f"{kind} metadata missing — train first"
        assert "SAMPLE_DEMO" in metadata["data_mix"]
        assert "OPEN_METEO" in metadata["data_mix"]
        assert metadata["metrics"]["seasonal_naive_baseline"]["MAE"] > 0
        assert "rain_lag1" in metadata["features"]
        if metadata["selected_for_serving"]:
            assert model is not None
    info = serving_info()
    assert info["price"]["model_version"]


def test_forecast_uses_artifact_or_falls_back(client):
    r = client.get("/api/forecasts/prices",
                   params={"market_id": 1, "horizon": 14}).json()
    assert len(r["points"]) == 14
    assert r["model_version"]  # artifact version or baseline version
    assert r["data_label"] in ("predicted", "predicted_from_sample")
    health = client.get("/api/health").json()
    assert "models" in health and "price" in health["models"]
    assert "SAMPLE_DEMO" in health["data_mix"]


def test_open_meteo_csv_import_path():
    """Processed real weather imports into weather_records as OPEN_METEO,
    deduped, without touching SAMPLE_DEMO rows."""
    from app.data_sources.open_meteo import (import_weather_rows,
                                             load_processed_csv)
    from app.database.db import Base, SessionLocal, engine
    from app.models.models import WeatherRecord
    from app.services.seed import seed
    Base.metadata.create_all(engine)
    db = SessionLocal()
    seed(db)
    weather = load_processed_csv(
        ROOT / "ml/datasets/processed/weather_open_meteo_daily.csv")
    rows = [{"district": district, "date": d, **vals}
            for (district, d), vals in list(weather.items())[:50]]
    first = import_weather_rows(db, rows)
    second = import_weather_rows(db, rows)
    assert first["imported"] + first["duplicates"] == 50
    assert second["imported"] == 0 and second["duplicates"] == 50
    assert db.query(WeatherRecord).filter_by(source="OPEN_METEO").count() >= 50
    assert db.query(WeatherRecord).filter_by(source="SAMPLE_DEMO").count() > 0
    db.close()
