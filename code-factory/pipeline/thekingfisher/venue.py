"""Coinbase-like venue / execution model for sandbox backtests.

Open fee/funding/lag assumptions documented below — not proprietary TKF physics.
TODO(thekingfisher): Swap for TKF + Coinbase Agents live/paper execution.
Live client (`coinbase-advanced-py`) is intentionally deferred — no API keys here.

Fee constants approximate Coinbase Advanced Trade public starter-tier schedule
(maker ~0.40%, taker ~0.60%). VIP tiers are listed for config only.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


# Documented open defaults (bps). Source: Coinbase Advanced Trade fee help pages.
COINBASE_FEE_TIERS: dict[str, dict[str, float]] = {
    "advanced_starter": {"maker_fee_bps": 40.0, "taker_fee_bps": 60.0},
    "advanced_mid": {"maker_fee_bps": 16.0, "taker_fee_bps": 26.0},
    "advanced_vip": {"maker_fee_bps": 0.0, "taker_fee_bps": 5.0},
}

DEFAULT_TIER = "advanced_starter"


@dataclass(frozen=True)
class VenueModel:
    """Sandbox venue: fees, funding, open lag, bar timing.

    Assumptions (open, documented):
    - Signals decide on bar i; execution uses open of bar i + open_lag_bars.
    - Orders are treated as taker by default (conservative Agents market path).
    - Perp funding accrues every `funding_interval_hours` (Coinbase-like 8h);
      when a bar carries a `funding` field, that rate is used instead of the flat
      `funding_bps_per_8h` prorate.
    """

    name: str = "coinbase"
    fee_tier: str = DEFAULT_TIER
    maker_fee_bps: float = 40.0
    taker_fee_bps: float = 60.0
    funding_bps_per_8h: float = 1.0
    funding_interval_hours: float = 8.0
    bar_hours: float = 1.0
    open_lag_bars: int = 1
    assume_taker: bool = True
    slippage_bps: float = 1.0

    @classmethod
    def coinbase(cls, tier: str = DEFAULT_TIER, **overrides: Any) -> VenueModel:
        fees = COINBASE_FEE_TIERS.get(tier) or COINBASE_FEE_TIERS[DEFAULT_TIER]
        payload = {
            "name": "coinbase",
            "fee_tier": tier if tier in COINBASE_FEE_TIERS else DEFAULT_TIER,
            "maker_fee_bps": fees["maker_fee_bps"],
            "taker_fee_bps": fees["taker_fee_bps"],
        }
        payload.update(overrides)
        return cls(**payload)

    def trade_fee_bps(self) -> float:
        return self.taker_fee_bps if self.assume_taker else self.maker_fee_bps

    def trade_fee_rate(self, cost_multiplier: float = 1.0) -> float:
        return (self.trade_fee_bps() + self.slippage_bps) / 10_000.0 * cost_multiplier

    def bars_per_funding_interval(self) -> float:
        if self.bar_hours <= 0:
            return 8.0
        return max(1.0, self.funding_interval_hours / self.bar_hours)

    def flat_funding_rate_per_bar(self, cost_multiplier: float = 1.0) -> float:
        """Prorate flat 8h funding bps across bars when bar has no funding field."""
        per_interval = self.funding_bps_per_8h / 10_000.0
        return (per_interval / self.bars_per_funding_interval()) * cost_multiplier

    def funding_payment(
        self,
        position: float,
        bar: dict[str, float],
        cost_multiplier: float = 1.0,
    ) -> float:
        """Signed funding: longs pay when funding > 0 (Coinbase-like convention)."""
        if "funding" in bar:
            rate = float(bar["funding"]) * cost_multiplier
        else:
            rate = self.flat_funding_rate_per_bar(cost_multiplier)
        return position * rate

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
