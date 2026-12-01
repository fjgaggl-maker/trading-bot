"""Broker-Schnittstelle und simulierter Paper-Broker.

Ein echter Broker (z. B. Alpaca oder ccxt) kann später als weitere Klasse
ergänzt werden, die dieselbe Schnittstelle erfüllt.
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

import pandas as pd


@dataclass
class Position:
    side: str
    qty: float
    entry: float
    stop_loss: float
    take_profit: float
    opened_at: pd.Timestamp
    reason: str


@dataclass
class Trade:
    side: str
    qty: float
    entry: float
    exit: float
    opened_at: pd.Timestamp
    closed_at: pd.Timestamp
    pnl: float
    exit_reason: str
    reason: str


class Broker(ABC):
    @abstractmethod
    def equity(self, price: Optional[float] = None) -> float: ...

    @abstractmethod
    def open_position(self, side: str, qty: float, price: float, stop_loss: float,
                      take_profit: float, ts: pd.Timestamp, reason: str) -> Position: ...

    @abstractmethod
    def close_position(self, pos: Position, price: float, ts: pd.Timestamp, exit_reason: str) -> Trade: ...


class PaperBroker(Broker):
    """Simuliert Orders mit Gebühren und Slippage. Kein echtes Geld."""

    def __init__(self, start_capital: float, fee_rate: float, slippage: float) -> None:
        self.cash = start_capital
        self.fee_rate = fee_rate
        self.slippage = slippage
        self.positions: list[Position] = []
        self.trades: list[Trade] = []

    def _fill(self, side: str, price: float, opening: bool) -> float:
        # Kaufen wird teurer, Verkaufen billiger
        buying = (side == "long") == opening
        return price * (1 + self.slippage) if buying else price * (1 - self.slippage)

    def equity(self, price: Optional[float] = None) -> float:
        value = self.cash
        for p in self.positions:
            mark = price if price is not None else p.entry
            value += (mark - p.entry) * p.qty if p.side == "long" else (p.entry - mark) * p.qty
        return value

    def open_position(self, side, qty, price, stop_loss, take_profit, ts, reason):
        fill = self._fill(side, price, opening=True)
        self.cash -= fill * qty * self.fee_rate
        pos = Position(side, qty, fill, stop_loss, take_profit, ts, reason)
        self.positions.append(pos)
        return pos

    def close_position(self, pos, price, ts, exit_reason):
        fill = self._fill(pos.side, price, opening=False)
        gross = (fill - pos.entry) * pos.qty if pos.side == "long" else (pos.entry - fill) * pos.qty
        fee = fill * pos.qty * self.fee_rate
        self.cash += gross - fee
        self.positions.remove(pos)
        # PnL inkl. Eröffnungs- und Schließungsgebühr
        pnl = gross - fee - pos.entry * pos.qty * self.fee_rate
        trade = Trade(pos.side, pos.qty, pos.entry, fill, pos.opened_at, ts, pnl, exit_reason, pos.reason)
        self.trades.append(trade)
        return trade
