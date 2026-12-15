"""Centralized configuration loader for LUMOVITA V3.0."""

import json
from pathlib import Path
from typing import Any, Dict

V3_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = V3_ROOT / "config" / "parameters.json"


def load_parameters(config_path: Path = DEFAULT_CONFIG_PATH) -> Dict[str, Any]:
    """Load centralized model parameters from parameters.json."""
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)


def val(node: Dict[str, Any], key: str) -> float:
    """Extract numeric value from a parameter record."""
    return float(node[key]["value"])
