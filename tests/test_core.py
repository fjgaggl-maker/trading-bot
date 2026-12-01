import sys
from datetime import date
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from tradingbot.broker import PaperBroker  # noqa: E402
from tradingbot.config import load_config  # noqa: E402
from tradingbot.data import make_sample  # noqa: E402
from tradingbot.engine import run  # noqa: E402
from tradingbot.indicators import ema, rsi  # noqa: E402
from tradingbot.risk import RiskManager, position_size  # noqa: E402

CFG = load_config(Path(__file__).parent.parent / "config.yaml")


def test_ema_constant_series():
    s = pd.Series([5.0] * 20)
    assert ema(s, 9).iloc[-1] == pytest.approx(5.0)


def test_rsi_bounds():
    up = pd.Series(range(1, 40), dtype=float)
    assert rsi(up, 14).iloc[-1] == pytest.approx(100.0)
    values = rsi(make_sample(days=2)["close"], 14).dropna()
    assert ((values >= 0) & (values <= 100)).all()


def test_position_size_limits_risk():
    qty = position_size(10_000, entry=100, stop_loss=98, risk_per_trade=0.01)
    assert qty == pytest.approx(50)          # 50 Stk x 2 Verlust = 100 = 1 %
    assert position_size(10_000, 100, 100, 0.01) == 0


def test_risk_manager_limits():
    rm = RiskManager(0.01, 0.03, 2, 3)
    rm.new_bar(date(2026, 1, 5), 10_000)
    assert rm.can_open(10_000, 0)[0]
    assert not rm.can_open(10_000, 2)[0]       # max. offene Positionen
    assert not rm.can_open(9_600, 0)[0]        # -4 % Tagesverlust
    for _ in range(3):
        rm.register_trade()
    assert not rm.can_open(10_000, 0)[0]       # max. Trades pro Tag
    rm.new_bar(date(2026, 1, 6), 10_000)
    assert rm.can_open(10_000, 0)[0]           # neuer Tag, Zähler zurück


def test_paper_broker_pnl_with_fees():
    b = PaperBroker(10_000, fee_rate=0.0, slippage=0.0)
    ts = pd.Timestamp("2026-01-05 10:00")
    pos = b.open_position("long", 10, 100, 95, 110, ts, "test")
    t = b.close_position(pos, 105, ts, "test")
    assert t.pnl == pytest.approx(50)
    assert b.cash == pytest.approx(10_050)


def test_live_mode_rejected(tmp_path):
    p = tmp_path / "c.yaml"
    p.write_text("mode: live\n")
    with pytest.raises(ValueError):
        load_config(p)


def test_engine_no_overnight_positions():
    res = run(make_sample(days=10), CFG)
    for t in res.trades:
        assert t.opened_at.date() == t.closed_at.date()
    m = res.metrics()
    assert m["trades"] == len(res.trades)
