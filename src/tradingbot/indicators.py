"""Technische Indikatoren (ohne externe TA-Bibliothek)."""
from __future__ import annotations

import pandas as pd


def ema(series: pd.Series, period: int) -> pd.Series:
    """Exponentieller gleitender Durchschnitt."""
    return series.ewm(span=period, adjust=False).mean()


def rsi(series: pd.Series, period: int = 14) -> pd.Series:
    """Relative Strength Index nach Wilder (0-100)."""
    delta = series.diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.ewm(alpha=1 / period, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1 / period, adjust=False).mean()
    rs = avg_gain / avg_loss
    out = 100 - 100 / (1 + rs)
    # Nur Gewinne -> RSI 100, keine Bewegung -> 50
    out = out.where(avg_loss != 0, 100.0)
    out = out.where(~((avg_gain == 0) & (avg_loss == 0)), 50.0)
    return out


def atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """Average True Range."""
    prev_close = df["close"].shift(1)
    tr = pd.concat(
        [
            df["high"] - df["low"],
            (df["high"] - prev_close).abs(),
            (df["low"] - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    return tr.ewm(alpha=1 / period, adjust=False).mean()


def add_indicators(df: pd.DataFrame, cfg: dict) -> pd.DataFrame:
    """Fügt alle Indikatoren aus der Strategie-Konfiguration hinzu."""
    s = cfg["strategy"]
    out = df.copy()
    out["ema_fast"] = ema(out["close"], s["ema_fast"])
    out["ema_slow"] = ema(out["close"], s["ema_slow"])
    out["ema_trend"] = ema(out["close"], s["ema_trend"])
    out["rsi"] = rsi(out["close"], s["rsi_period"])
    out["atr"] = atr(out, s["atr_period"])
    return out
