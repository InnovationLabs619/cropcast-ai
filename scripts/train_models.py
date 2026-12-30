#!/usr/bin/env python3
"""Train/evaluate all CROPCAST models end-to-end and save serving artifacts.

Data mix: SAMPLE_DEMO mandi prices/arrivals/production + real OPEN_METEO
weather features (ml/datasets/processed/weather_open_meteo_daily.csv; refresh
with scripts/fetch_weather.py). Metrics are NOT real-world accuracy.

Safety: defaults to a local SQLite DB (seeded SAMPLE_DEMO) so it never
touches production Supabase by accident. Set DATABASE_URL explicitly to
train against another database.

Outputs:
  ml/evaluation/report.md + report.json   (model card / evaluation)
  backend/app/artifacts/{price,arrivals}_model.joblib + .json
  ml/saved_models/{price,arrivals}_model.joblib + .json  (mirror)
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
os.environ.setdefault(
    "DATABASE_URL", f"sqlite:///{ROOT / 'backend' / 'cropcast_train.db'}")
sys.path.insert(0, str(ROOT / "backend"))

from app.database.db import Base, SessionLocal, engine  # noqa: E402
from app.services.seed import seed  # noqa: E402
from app.services.training import train_all  # noqa: E402


def main():
    Base.metadata.create_all(engine)
    db = SessionLocal()
    seed(db)
    result = train_all(db)
    db.close()

    out_dir = ROOT / "ml" / "evaluation"
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "report.json").write_text(json.dumps(result, indent=2))

    lines = [
        "# CROPCAST AI — ML Evaluation Report / Model Card", "",
        f"Trained: {result['trained_at']}",
        f"Data mix: **{result['data_mix']}**",
        f"Weather source: {result.get('weather_source')} "
        f"({result.get('weather_rows_available')} district-days available)",
        "", f"> {result['warning']}", "",
        "Chronological holdout (last 20% of dates) for price/arrivals; "
        "baselines always shown. The best price/arrivals model by holdout "
        "MAE is refit on all data and saved as the serving artifact "
        "(`backend/app/artifacts/`, mirrored to `ml/saved_models/`); the "
        "forecast service falls back to the seasonal-trend baseline if no "
        "artifact is present. Production serving stays on the "
        "historical-yield baseline. XGBoost/LightGBM are not installed and "
        "were not added (Render free-tier size); HistGradientBoosting "
        "covers gradient boosting from sklearn.", "",
    ]
    for r in result["results"]:
        lines += [f"## {r['model']} — {r['status']}", ""]
        if r.get("selected_model"):
            lines.append(f"Selected: **{r['selected_model']}**"
                         + (f" (`{r['model_version']}`)"
                            if r.get("model_version") else "")
                         + (" — serving artifact saved"
                            if r.get("selected_for_serving") else ""))
        if r.get("test_period"):
            lines.append(f"Test period: {r['test_period']}")
        if r.get("features"):
            lines.append(f"Features: {', '.join(r['features'])}")
        if r.get("note"):
            lines.append(r["note"])
        lines += ["", "```json",
                  json.dumps(r.get("metrics", {}), indent=2), "```", ""]
    lines += [
        "## Limitations", "",
        "- Targets are SAMPLE_DEMO (synthetic): holdout metrics measure how "
        "well models fit the synthetic generator, NOT real mandi behaviour.",
        "- Weather features are real Open-Meteo reanalysis (CC BY 4.0); at "
        "serving time future weather is approximated by district seasonal "
        "averages.",
        "- Retrain after importing real AGMARKNET prices/arrivals "
        "(data.gov.in key) and DES production; only then claim live "
        "forecast quality. Forecasts are never guaranteed prices.",
        "- Glut-risk output is a heuristic rule, not a calibrated "
        "probability.", "",
    ]
    (out_dir / "report.md").write_text("\n".join(lines))
    print(json.dumps(result, indent=2))
    print("Wrote ml/evaluation/report.md + report.json and serving artifacts")


if __name__ == "__main__":
    main()
