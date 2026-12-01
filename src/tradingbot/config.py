"""Lädt config.yaml."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml


def load_config(path: str | Path = "config.yaml") -> dict[str, Any]:
    """Liest die YAML-Konfiguration und prüft den Modus."""
    with open(path, encoding="utf-8") as f:
        cfg = yaml.safe_load(f)
    if cfg.get("mode") != "paper":
        raise ValueError(
            "Dieses MVP unterstützt nur mode: paper. Live-Trading ist bewusst nicht enthalten."
        )
    return cfg
