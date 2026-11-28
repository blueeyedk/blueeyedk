"""Tests for BacktestEngine fee / lag hooks."""

from __future__ import annotations

from fixtures.synthetic_bars import make_bars
from pipeline.backtest import BacktestEngine
from pipeline.thekingfisher.interfaces import VenueModel


def _always_long(bars, i, params):
    return 1.0


def test_backtest_applies_costs_and_returns_metrics() -> None:
    bars = make_bars(n=80, seed=3)
    engine = BacktestEngine(venue=VenueModel(taker_fee_bps=10.0, open_lag_bars=1))
    result = engine.run(bars, _always_long, params={}, risk_cfg={"max_position": 1.0})
    assert "sharpe" in result
    assert result["n_trades"] >= 1
    assert any(t["fee"] > 0 for t in result["trades"])


def test_higher_cost_multiplier_reduces_equity() -> None:
    bars = make_bars(n=80, seed=3)
    engine = BacktestEngine()
    base = engine.run(bars, _always_long, cost_multiplier=1.0)
    stress = engine.run(bars, _always_long, cost_multiplier=2.0)
    assert stress["equity"] <= base["equity"]
