"""Synthetic OHLCV + funding bars for sandbox demos."""

from __future__ import annotations

import math
from typing import Any


def make_bars(
    n: int = 240,
    start_price: float = 100.0,
    seed: int = 7,
    drift: float = 0.0002,
    vol: float = 0.01,
) -> list[dict[str, float]]:
    """Deterministic pseudo-random bars (no numpy dependency)."""
    bars: list[dict[str, float]] = []
    price = start_price
    state = seed
    for i in range(n):
        # Simple LCG
        state = (1103515245 * state + 12345) % (2**31)
        u = state / (2**31)
        shock = (u - 0.5) * 2 * vol
        # Mild mean-reverting sine component for open strategies to latch onto.
        cyclical = 0.002 * math.sin(i / 8.0)
        ret = drift + shock + cyclical
        open_px = price
        close_px = max(0.01, open_px * (1.0 + ret))
        high = max(open_px, close_px) * (1.0 + abs(shock) * 0.5)
        low = min(open_px, close_px) * (1.0 - abs(shock) * 0.5)
        funding = 0.0001 * math.sin(i / 12.0)
        # Correlated but distinct "pair" path for pairs_zscore demos.
        pair_close = close_px * (1.0 + 0.01 * math.sin(i / 10.0 + 0.4))
        basis = funding + 0.00005 * math.sin(i / 9.0)
        bars.append(
            {
                "open": open_px,
                "high": high,
                "low": low,
                "close": close_px,
                "volume": 1000.0 + 100.0 * abs(shock) * 100,
                "funding": funding,
                "pair_close": pair_close,
                "basis": basis,
            }
        )
        price = close_px
    return bars


def split_is_oos(
    bars: list[dict[str, float]], is_frac: float = 0.7
) -> tuple[list[dict[str, float]], list[dict[str, float]]]:
    cut = max(10, int(len(bars) * is_frac))
    cut = min(cut, len(bars) - 10)
    return bars[:cut], bars[cut:]


def transfer_bars_from(
    bars: list[dict[str, float]], scale: float = 0.85, seed: int = 99
) -> list[dict[str, float]]:
    """Cross-asset transfer fixture: rescaled synthetic path."""
    return make_bars(
        n=len(bars),
        start_price=float(bars[0]["close"]) * scale,
        seed=seed,
        drift=0.0001,
        vol=0.012,
    )


def seal_payload_for(strategy_id: str, oos: list[dict[str, float]]) -> dict[str, Any]:
    return {
        "strategy_id": strategy_id,
        "oos_bars": oos,
        "transfer_bars": transfer_bars_from(oos),
        "format": "json_fixture",  # parquet-shaped conceptually; JSON for sandbox
    }
