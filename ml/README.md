# ML
Training/evaluation code lives in `backend/app/services/training.py` (shared with the
admin "train" endpoint) and is run via `scripts/train_models.py`.
- `preprocessing/` + `features/`: see backend/app/services/preprocessing.py and the
  lag/rolling/calendar feature builder in training.py (no future leakage).
- `training/` `evaluation/` `inference/`: evaluation/report.md+json are generated;
  inference serving logic is backend/app/services/forecast.py (seasonal-trend baseline
  + deterministic glut-risk engine).
- `datasets/sample/`: CSV import templates. `datasets/raw|processed/`: drop real
  AGMARKNET/DES/IMD exports here before importing.
- XGBoost/LightGBM are optional upgrades; RandomForest + baselines are the verified path.
