"""Trained-model artifact storage/loading.

Artifacts live in backend/app/artifacts/ (inside the Render rootDir, so they
deploy with the backend) and are mirrored to ml/saved_models/ by the training
script. Each artifact is a joblib file + a JSON metadata/model-card file.
Loading is cached and fails soft: any problem returns None and the forecast
service falls back to the transparent seasonal-trend baseline.
"""
import json
import os
from pathlib import Path

ARTIFACT_DIR = Path(__file__).resolve().parent.parent / "artifacts"
REPO_ML_DIR = Path(__file__).resolve().parents[3] / "ml" / "saved_models"

_cache = {}


def artifact_paths(kind: str):
    return (ARTIFACT_DIR / f"{kind}_model.joblib",
            ARTIFACT_DIR / f"{kind}_model.json")


def save_artifact(kind: str, model, metadata: dict, mirror=True):
    import joblib
    ARTIFACT_DIR.mkdir(parents=True, exist_ok=True)
    model_path, meta_path = artifact_paths(kind)
    joblib.dump(model, model_path, compress=3)
    meta_path.write_text(json.dumps(metadata, indent=2))
    written = [str(model_path), str(meta_path)]
    if mirror:
        try:
            REPO_ML_DIR.mkdir(parents=True, exist_ok=True)
            joblib.dump(model, REPO_ML_DIR / f"{kind}_model.joblib", compress=3)
            (REPO_ML_DIR / f"{kind}_model.json").write_text(
                json.dumps(metadata, indent=2))
            written += [str(REPO_ML_DIR / f"{kind}_model.joblib"),
                        str(REPO_ML_DIR / f"{kind}_model.json")]
        except OSError:
            pass  # mirror is best-effort (e.g. read-only deploy filesystem)
    _cache.pop(kind, None)
    return written


def load_metadata(kind: str):
    _model_path, meta_path = artifact_paths(kind)
    candidates = [meta_path, REPO_ML_DIR / f"{kind}_model.json"]
    for path in candidates:
        try:
            if path.exists():
                return json.loads(path.read_text())
        except (OSError, json.JSONDecodeError):
            continue
    return None


def load_artifact(kind: str):
    """Returns (model, metadata) or (None, metadata-or-None). Cached."""
    if kind in _cache:
        return _cache[kind]
    metadata = load_metadata(kind)
    model = None
    model_path, _meta_path = artifact_paths(kind)
    for path in (model_path, REPO_ML_DIR / f"{kind}_model.joblib"):
        try:
            if path.exists():
                import joblib
                model = joblib.load(path)
                break
        except Exception:
            model = None
    _cache[kind] = (model, metadata)
    return _cache[kind]


def clear_cache():
    _cache.clear()


def serving_info():
    """Honest summary for /api/health and model endpoints."""
    info = {}
    for kind in ("price", "arrivals"):
        # Metadata only: do NOT load the model here. /api/health is hit by
        # Render health checks; loading both RandomForests (and sklearn)
        # pushed the 512MB free instance over its memory limit (OOM deploy
        # failure 2026-12-30). Models load lazily on first forecast.
        metadata = load_metadata(kind)
        model_path, _ = artifact_paths(kind)
        model = object() if model_path.exists() else None
        if metadata:
            info[kind] = {
                "model_version": metadata.get("model_version"),
                "algorithm": metadata.get("algorithm"),
                "selected_for_serving": metadata.get("selected_for_serving"),
                "artifact_loaded": model is not None,
                "trained_at": metadata.get("trained_at"),
                "data_mix": metadata.get("data_mix"),
                "test_metrics": (metadata.get("metrics") or {}).get(
                    metadata.get("selected_algorithm_key", "")),
            }
        else:
            info[kind] = {"model_version": None, "artifact_loaded": False,
                          "selected_for_serving": False,
                          "note": "No trained artifact; baseline serving."}
    return info
