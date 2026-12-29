"""File locations and settings shared by the command line and the web page."""

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LOG = ROOT / "data" / "uber_replayed_outage_error_logs.csv"
TEAM_MAP = ROOT / "team_map.json"
SETTINGS = ROOT / "settings.json"
OUTAGES = [f"OUT-{number:02d}" for number in range(1, 7)]

KEY_NAME = "OPENROUTER_API_KEY"
MODEL_NAME = "OPENROUTER_MODEL"


def read_key():
    """Return the API key. It is read here and nowhere else."""
    return os.environ.get(KEY_NAME, "").strip()


def read_model():
    """Return the model id: OPENROUTER_MODEL if set, else settings.json."""
    override = os.environ.get(MODEL_NAME, "").strip()
    return override or json.loads(SETTINGS.read_text(encoding="utf-8"))["model"]
