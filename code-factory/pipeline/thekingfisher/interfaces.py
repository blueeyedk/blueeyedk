"""Replaceable TheKingFisher-shaped interfaces.

TODO(thekingfisher): Swap these stubs for the real package when available.
Do not invent proprietary TheKingFisher logic here — keep seams thin.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence


# Open archetypes only — not proprietary TKF catalogs.
OPEN_ARCHETYPES: dict[str, dict[str, Any]] = {
    "mean_reversion": {
        "description": "Simple z-score fade on synthetic returns (open demo).",
        "default_symbols": ["BTC-USD", "ETH-USD"],
    },
    "momentum_breakout": {
        "description": "N-bar high breakout with open lag (open demo).",
        "default_symbols": ["BTC-USD", "SOL-USD"],
    },
    "funding_carry": {
        "description": "Sign of synthetic funding as a carry proxy (open demo).",
        "default_symbols": ["BTC-PERP", "ETH-PERP"],
    },
}


@dataclass(frozen=True)
class VenueModel:
    """Fee / funding / lag defaults shaped like a Coinbase Agents venue.

    TODO(thekingfisher): Replace with TKF + Coinbase Agents execution model.
    """

    name: str = "coinbase"
    maker_fee_bps: float = 4.0
    taker_fee_bps: float = 6.0
    funding_bps_per_8h: float = 1.0
    open_lag_bars: int = 1


@dataclass
class SignalContext:
    """Minimal signal context for open demo strategies.

    TODO(thekingfisher): Replace with TKF signal primitives.
    """

    symbol: str
    bars: Sequence[dict[str, float]]
    params: dict[str, Any]


def bars_to_returns(closes: Sequence[float]) -> list[float]:
    """Simple close-to-close returns (open helper, not TKF logic)."""
    if len(closes) < 2:
        return []
    out: list[float] = []
    for i in range(1, len(closes)):
        prev = closes[i - 1]
        out.append(0.0 if prev == 0 else (closes[i] - prev) / prev)
    return out


class ArchetypeCatalog:
    """Static open archetype catalog.

    TODO(thekingfisher): Load real TKF archetypes.
    """

    @staticmethod
    def list_archetypes() -> list[str]:
        return sorted(OPEN_ARCHETYPES.keys())

    @staticmethod
    def resolve(archetype: str) -> dict[str, Any]:
        if archetype not in OPEN_ARCHETYPES:
            raise KeyError(
                f"Unknown archetype '{archetype}'. "
                f"Open demos: {sorted(OPEN_ARCHETYPES)}"
            )
        return dict(OPEN_ARCHETYPES[archetype])


class ForensicHeuristics:
    """Lightweight forensic heuristics on IS trade logs.

    TODO(thekingfisher): Swap for TKF ForensicAuditor (MC boot, sizing inversion, etc.).
    """

    @staticmethod
    def score(is_log: list[dict[str, Any]]) -> dict[str, Any]:
        if not is_log:
            return {
                "hard_flag": True,
                "reasons": ["empty_is_log"],
                "outlier_ratio": 1.0,
                "stagnation": True,
            }

        pnls = [float(row.get("pnl", 0.0)) for row in is_log]
        abs_pnls = [abs(p) for p in pnls]
        mean_abs = sum(abs_pnls) / len(abs_pnls) if abs_pnls else 0.0
        outliers = sum(1 for p in abs_pnls if mean_abs > 0 and p > 5 * mean_abs)
        outlier_ratio = outliers / len(abs_pnls)
        # Stagnation: last third of trades nearly flat vs first third.
        n = len(pnls)
        third = max(1, n // 3)
        early = sum(pnls[:third])
        late = sum(pnls[-third:])
        stagnation = abs(late) < 0.05 * max(abs(early), 1e-9) and abs(early) > 0
        # Sizing inversion proxy: large losses after positive streaks (synthetic).
        sizing_inversion = False
        streak = 0
        for p in pnls:
            if p > 0:
                streak += 1
            else:
                if streak >= 3 and p < -3 * mean_abs and mean_abs > 0:
                    sizing_inversion = True
                streak = 0

        hard_flag = outlier_ratio > 0.25 or sizing_inversion
        reasons: list[str] = []
        if outlier_ratio > 0.25:
            reasons.append("outlier_ratio")
        if sizing_inversion:
            reasons.append("sizing_inversion")
        if stagnation:
            reasons.append("stagnation")

        return {
            "hard_flag": hard_flag,
            "reasons": reasons,
            "outlier_ratio": outlier_ratio,
            "stagnation": stagnation,
            "sizing_inversion": sizing_inversion,
        }
