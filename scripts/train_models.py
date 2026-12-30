#!/usr/bin/env python3
"""Train/evaluate all models on DB data (SAMPLE_DEMO until real imports).
Writes ml/evaluation/report.md + report.json with actual metrics."""
import json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))
os.chdir(os.path.join(os.path.dirname(__file__), "..", "backend"))
from app.database.db import Base, engine, SessionLocal
from app.services.seed import seed
from app.services.training import train_all

Base.metadata.create_all(engine)
db = SessionLocal(); seed(db)
result = train_all(db)
out_dir = os.path.join(os.path.dirname(__file__), "..", "ml", "evaluation")
os.makedirs(out_dir, exist_ok=True)
with open(os.path.join(out_dir, "report.json"), "w") as f: json.dump(result, f, indent=2)
lines = ["# CROPCAST AI — ML Evaluation Report", "",
         f"Trained: {result['trained_at']}  |  Data: **{result['data_label']}** (synthetic, deterministic seed)",
         "", f"> {result['warning']}", "",
         "Chronological train/test splits only. Baselines always shown. "
         "Serving model remains the transparent seasonal-trend baseline until a trained model "
         "beats it on real imported data and an admin activates it.", ""]
for r in result["results"]:
    lines += [f"## {r['model']} — {r['status']}", ""]
    if r.get("test_period"): lines.append(f"Test period: {r['test_period']}")
    lines += ["```json", json.dumps(r.get("metrics", {}), indent=2), "```", ""]
with open(os.path.join(out_dir, "report.md"), "w") as f: f.write("\n".join(lines))
print(json.dumps(result, indent=2))
print("Wrote ml/evaluation/report.md and report.json")
