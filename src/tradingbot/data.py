"""Kursdaten laden oder Beispieldaten erzeugen."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

REQUIRED = ["open", "high", "low", "close", "volume"]


def load_csv(path: str | Path) -> pd.DataFrame:
    """Liest OHLCV-Daten aus einer CSV mit Spalte 'timestamp'."""
    df = pd.read_csv(path, parse_dates=["timestamp"]).set_index("timestamp").sort_index()
    missing = [c for c in REQUIRED if c not in df.columns]
    if missing:
        raise ValueError(f"Fehlende Spalten in {path}: {missing}")
    return df[REQUIRED].astype(float)


def make_sample(days: int = 30, bars_per_day: int = 78, seed: int = 42, start_price: float = 100.0) -> pd.DataFrame:
    """Erzeugt zufällige 5-Minuten-Kerzen (Börsenzeit 9:30-16:00) als Testdaten.

    Achtung: Zufallsdaten. Ergebnisse darauf sagen nichts über echte Märkte aus.
    """
    rng = np.random.default_rng(seed)
    rows = []
    price = start_price
    day = pd.Timestamp("2026-01-05")
    made = 0
    while made < days:
        if day.weekday() < 5:
            drift = rng.normal(0, 0.0004)
            for b in range(bars_per_day):
                ts = day + pd.Timedelta(hours=9, minutes=30) + pd.Timedelta(minutes=5 * b)
                ret = drift + rng.normal(0, 0.002)
                open_ = price
                close = price * (1 + ret)
                high = max(open_, close) * (1 + abs(rng.normal(0, 0.0008)))
                low = min(open_, close) * (1 - abs(rng.normal(0, 0.0008)))
                rows.append((ts, open_, high, low, close, float(rng.integers(1_000, 10_000))))
                price = close
            made += 1
        day += pd.Timedelta(days=1)
    df = pd.DataFrame(rows, columns=["timestamp", *REQUIRED]).set_index("timestamp")
    return df
