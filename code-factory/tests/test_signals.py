"""Tests for causal signal primitives and expanded archetypes."""

from __future__ import annotations

from fixtures.open_strategies import STRATEGY_LIBRARY
from fixtures.synthetic_bars import make_bars
from pipeline.thekingfisher.archetypes import ArchetypeCatalog
from pipeline.thekingfisher.signals import (
    atr,
    prior_high,
    rolling_zscore,
    spread_zscore,
)


def test_archetype_catalog_includes_new_families() -> None:
    names = ArchetypeCatalog.list_archetypes()
    for expected in (
        "mean_reversion",
        "momentum_breakout",
        "funding_carry",
        "pairs_zscore",
        "vol_breakout",
        "basis_fade",
    ):
        assert expected in names
        assert expected in STRATEGY_LIBRARY
    families = ArchetypeCatalog.families()
    assert "pairs" in families
    assert "volatility" in families


def test_rolling_zscore_and_prior_high_are_causal() -> None:
    bars = make_bars(n=40, seed=11)
    closes = [float(b["close"]) for b in bars]
    z = rolling_zscore(closes[:20], window=10)
    assert z is not None
    # prior_high excludes current bar
    highs = [float(b["high"]) for b in bars[:15]]
    ph = prior_high(highs, lookback=5)
    assert ph is not None
    assert ph == max(highs[-6:-1])


def test_spread_zscore_and_atr() -> None:
    bars = make_bars(n=50, seed=5)
    a = [float(b["close"]) for b in bars]
    b = [float(b["pair_close"]) for b in bars]
    z = spread_zscore(a, b, window=12)
    assert z is not None
    assert atr(bars[:20], window=14) is not None


def test_new_demo_signals_return_finite() -> None:
    bars = make_bars(n=60, seed=2)
    for name, fn in STRATEGY_LIBRARY.items():
        val = fn(bars[:30], 29, {})
        assert isinstance(val, float), name
        assert -1.0 <= val <= 1.0, name
