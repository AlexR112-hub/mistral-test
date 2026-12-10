from __future__ import annotations

from pathlib import Path

import yaml


def load_config(path: str | Path = "config.yaml") -> dict:
    with open(path, "r", encoding="utf-8") as fh:
        config = yaml.safe_load(fh)
    _validate(config)
    return config


def _validate(config: dict):
    for key in ("profile", "sources", "scoring", "digest", "db_path"):
        if key not in config:
            raise ValueError(f"config missing required key: {key}")
    if not config["sources"]:
        raise ValueError("no sources configured")
