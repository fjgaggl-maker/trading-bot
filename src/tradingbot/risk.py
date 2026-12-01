"""Risikomanagement: Positionsgröße und Tageslimits. Nicht abschaltbar."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date


def position_size(equity: float, entry: float, stop_loss: float, risk_per_trade: float) -> float:
    """Stückzahl so, dass ein Stop-Loss höchstens risk_per_trade des Kontos kostet."""
    risk_per_unit = abs(entry - stop_loss)
    if risk_per_unit <= 0 or equity <= 0:
        return 0.0
    return (equity * risk_per_trade) / risk_per_unit


@dataclass
class RiskManager:
    risk_per_trade: float
    max_daily_loss: float
    max_open_positions: int
    max_trades_per_day: int
    _day: date | None = field(default=None, init=False)
    _day_start_equity: float = field(default=0.0, init=False)
    _trades_today: int = field(default=0, init=False)

    @classmethod
    def from_config(cls, cfg: dict) -> "RiskManager":
        r = cfg["risk"]
        return cls(r["risk_per_trade"], r["max_daily_loss"], r["max_open_positions"], r["max_trades_per_day"])

    def new_bar(self, day: date, equity: float) -> None:
        """Setzt die Tageszähler zurück, wenn ein neuer Tag beginnt."""
        if day != self._day:
            self._day = day
            self._day_start_equity = equity
            self._trades_today = 0

    def daily_limit_hit(self, equity: float) -> bool:
        if self._day_start_equity <= 0:
            return False
        return (equity - self._day_start_equity) / self._day_start_equity <= -self.max_daily_loss

    def can_open(self, equity: float, open_positions: int) -> tuple[bool, str]:
        if self.daily_limit_hit(equity):
            return False, "Tagesverlust-Limit erreicht"
        if open_positions >= self.max_open_positions:
            return False, "Max. offene Positionen erreicht"
        if self._trades_today >= self.max_trades_per_day:
            return False, "Max. Trades pro Tag erreicht"
        return True, "ok"

    def register_trade(self) -> None:
        self._trades_today += 1
