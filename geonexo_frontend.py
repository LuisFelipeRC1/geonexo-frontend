from __future__ import annotations

import os
from pathlib import Path

from geonexo.data import WELLS, download_waid_sample, load_waid_sample

DEFAULT_MODEL_REPO_ID = "LuisFelipeRC/geonexo-models"
DEFAULT_MODEL_REVISION = "main"


def resolve_model_config(secrets=None, environ=None) -> tuple[str, str, str | None]:
    secrets = secrets or {}
    environ = environ or os.environ
    repo_id = secrets.get("GEONEXO_MODEL_REPO_ID") or environ.get("GEONEXO_MODEL_REPO_ID") or DEFAULT_MODEL_REPO_ID
    revision = secrets.get("GEONEXO_MODEL_REVISION") or environ.get("GEONEXO_MODEL_REVISION") or DEFAULT_MODEL_REVISION
    token = secrets.get("HF_TOKEN") or environ.get("HF_TOKEN") or environ.get("HUGGINGFACE_HUB_TOKEN")
    return str(repo_id), str(revision), str(token) if token else None


def load_demo_catalog(cache_directory: str | Path | None = None, well_id: str | None = None):
    cache_directory = Path(cache_directory or Path(__file__).resolve().parent / ".cache" / "waid")
    cache_directory.mkdir(parents=True, exist_ok=True)
    wells = {}
    selected = {well_id: WELLS[well_id]} if well_id else WELLS
    for well_id, (_, prefix) in selected.items():
        sample_path = cache_directory / f"{prefix}_amp_sample.csv"
        download_waid_sample(well_id, rows=240, destination=sample_path)
        wells[well_id] = load_waid_sample(sample_path, well_id)
    return wells
