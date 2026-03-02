"""Configuration loader for the repricing system."""

from __future__ import annotations

import json
import os
from functools import lru_cache


@lru_cache(maxsize=1)
def load_config(path: str | None = None) -> dict:
    """Load JSON configuration from disk and cache the result.

    Parameters
    ----------
    path: str | None
        Optional explicit path to the JSON config file.
    """
    config_path = path or os.environ.get("REPRICER_CONFIG", "config.json")
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)
