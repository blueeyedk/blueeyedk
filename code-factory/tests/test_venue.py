"""Tests for Coinbase-like venue fee / funding model."""

from __future__ import annotations

from fixtures.synthetic_bars import make_bars
from pipeline.backtest import BacktestEngine
from pipeline.thekingfisher.venue import COINBASE_FEE_TIERS, VenueModel


def test_coinbase_starter_tier_defaults() -> None:
    venue = VenueModel.coinbase()
    assert venue.name == "coinbase"
    assert venue.fee_tier == "advanced_starter"
    assert venue.maker_fee_bps == COINBASE_FEE_TIERS["advanced_starter"]["maker_fee_bps"]
    assert venue.taker_fee_bps == 60.0
    assert venue.open_lag_bars == 1
    assert venue.assume_taker is True


def test_vip_tier_lower_fees() -> None:
    vip = VenueModel.coinbase(tier="advanced_vip")
    starter = VenueModel.coinbase()
    assert vip.taker_fee_bps < starter.taker_fee_bps


def test_funding_uses_bar_field_when_present() -> None:
    venue = VenueModel.coinbase()
    bar = {"funding": 0.001}
    payment = venue.funding_payment(position=1.0, bar=bar)
    assert abs(payment - 0.001) < 1e-12


def test_flat_funding_prorate_without_bar_field() -> None:
    venue = VenueModel.coinbase(funding_bps_per_8h=8.0, bar_hours=1.0)
    # 8 bps / 8h → 1e-4 per interval → /8 bars → 1.25e-5 per bar
    rate = venue.flat_funding_rate_per_bar()
    assert abs(rate - (0.0008 / 8.0)) < 1e-12
    payment = venue.funding_payment(1.0, bar={})
    assert abs(payment - rate) < 1e-12


def test_backtest_embeds_venue_dict() -> None:
    bars = make_bars(n=40, seed=1)

    def always_long(bars, i, params):
        return 1.0

    engine = BacktestEngine(venue=VenueModel.coinbase())
    result = engine.run(bars, always_long)
    assert result["venue"]["fee_tier"] == "advanced_starter"
    assert result["n_trades"] >= 1
