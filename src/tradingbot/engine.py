"""Simulations-Engine für Backtest und Paper-Trading (Kerze für Kerze)."""
from __future__ import annotations

import logging
from dataclasses import dataclass

import numpy as np
import pandas as pd

from .broker import PaperBroker, Trade
from .indicators import add_indicators
from .risk import RiskManager, position_size
from .strategy import generate_signal

log = logging.getLogger("tradingbot")


@dataclass
class Result:
    trades: list[Trade]
    equity_curve: pd.Series
    start_capital: float

    def metrics(self) -> dict[str, float]:
        eq = self.equity_curve
        pnls = np.array([t.pnl for t in self.trades])
        wins, losses = pnls[pnls > 0], pnls[pnls <= 0]
        peak = eq.cummax()
        daily = eq.resample("1D").last().dropna().pct_change().dropna()
        sharpe = float(daily.mean() / daily.std() * np.sqrt(252)) if len(daily) > 1 and daily.std() > 0 else 0.0
        return {
            "rendite_pct": float((eq.iloc[-1] / self.start_capital - 1) * 100) if len(eq) else 0.0,
            "trades": float(len(pnls)),
            "winrate_pct": float(len(wins) / len(pnls) * 100) if len(pnls) else 0.0,
            "profit_factor": float(wins.sum() / -losses.sum()) if losses.sum() < 0 else float("inf") if len(wins) else 0.0,
            "max_drawdown_pct": float(((eq - peak) / peak).min() * 100) if len(eq) else 0.0,
            "sharpe": sharpe,
        }


def run(df: pd.DataFrame, cfg: dict) -> Result:
    """Spielt die Daten Kerze für Kerze ab. Einstieg zum Schlusskurs der Signalkerze."""
    acc = cfg["account"]
    broker = PaperBroker(acc["start_capital"], acc["fee_rate"], acc["slippage"])
    risk = RiskManager.from_config(cfg)
    data = add_indicators(df, cfg)
    warmup = cfg["strategy"]["ema_trend"]
    dates = data.index.normalize()
    is_last_of_day = np.append(dates[1:] != dates[:-1], True)
    equity_points: list[tuple[pd.Timestamp, float]] = []

    for i in range(len(data)):
        ts, row = data.index[i], data.iloc[i]
        risk.new_bar(ts.date(), broker.equity(row["open"]))

        # 1) Offene Positionen: Stop-Loss zuerst prüfen (vorsichtige Annahme)
        for pos in list(broker.positions):
            hit_sl = row["low"] <= pos.stop_loss if pos.side == "long" else row["high"] >= pos.stop_loss
            hit_tp = row["high"] >= pos.take_profit if pos.side == "long" else row["low"] <= pos.take_profit
            if hit_sl:
                t = broker.close_position(pos, pos.stop_loss, ts, "stop_loss")
                log.info("%s SCHLIESSEN %s @ %.2f (Stop-Loss) PnL %.2f", ts, t.side, t.exit, t.pnl)
            elif hit_tp:
                t = broker.close_position(pos, pos.take_profit, ts, "take_profit")
                log.info("%s SCHLIESSEN %s @ %.2f (Take-Profit) PnL %.2f", ts, t.side, t.exit, t.pnl)

        # 2) Tagesende: alles schließen (kein Übernacht-Risiko)
        if is_last_of_day[i]:
            for pos in list(broker.positions):
                t = broker.close_position(pos, row["close"], ts, "tagesende")
                log.info("%s SCHLIESSEN %s @ %.2f (Tagesende) PnL %.2f", ts, t.side, t.exit, t.pnl)
        elif i >= warmup:
            # 3) Neues Signal nur, wenn alle Risikoregeln erfüllt sind
            sig = generate_signal(data, i, cfg)
            if sig:
                equity = broker.equity(row["close"])
                ok, why = risk.can_open(equity, len(broker.positions))
                if ok:
                    qty = position_size(equity, sig.entry, sig.stop_loss, risk.risk_per_trade)
                    if qty > 0:
                        broker.open_position(sig.side, qty, sig.entry, sig.stop_loss, sig.take_profit, ts, sig.reason)
                        risk.register_trade()
                        log.info("%s ÖFFNEN %s %.2f Stk @ %.2f SL %.2f TP %.2f | %s",
                                 ts, sig.side, qty, sig.entry, sig.stop_loss, sig.take_profit, sig.reason)
                else:
                    log.debug("%s Signal %s verworfen: %s", ts, sig.side, why)

        equity_points.append((ts, broker.equity(row["close"])))

    curve = pd.Series(dict(equity_points), name="equity")
    return Result(broker.trades, curve, acc["start_capital"])
