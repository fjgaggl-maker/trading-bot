"""Trendfolge-Strategie: EMA-Cross mit Trend- und RSI-Filter."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Optional

import pandas as pd

Side = Literal["long", "short"]


@dataclass
class Signal:
    side: Side
    entry: float
    stop_loss: float
    take_profit: float
    reason: str


def generate_signal(df: pd.DataFrame, i: int, cfg: dict) -> Optional[Signal]:
    """Prüft Kerze i auf ein Einstiegssignal. Nutzt nur Daten bis einschließlich i."""
    if i < 1:
        return None
    s = cfg["strategy"]
    row, prev = df.iloc[i], df.iloc[i - 1]
    if pd.isna(row["atr"]) or row["atr"] <= 0:
        return None

    crossed_up = prev["ema_fast"] <= prev["ema_slow"] and row["ema_fast"] > row["ema_slow"]
    crossed_down = prev["ema_fast"] >= prev["ema_slow"] and row["ema_fast"] < row["ema_slow"]
    risk = s["stop_atr_mult"] * row["atr"]
    price = float(row["close"])

    if crossed_up and price > row["ema_trend"] and row["rsi"] < s["rsi_long_max"]:
        return Signal(
            "long", price, price - risk, price + s["take_profit_rr"] * risk,
            f"EMA{s['ema_fast']} kreuzt über EMA{s['ema_slow']}, Kurs über EMA{s['ema_trend']}, RSI {row['rsi']:.0f}",
        )
    if crossed_down and price < row["ema_trend"] and row["rsi"] > s["rsi_short_min"]:
        return Signal(
            "short", price, price + risk, price - s["take_profit_rr"] * risk,
            f"EMA{s['ema_fast']} kreuzt unter EMA{s['ema_slow']}, Kurs unter EMA{s['ema_trend']}, RSI {row['rsi']:.0f}",
        )
    return None
