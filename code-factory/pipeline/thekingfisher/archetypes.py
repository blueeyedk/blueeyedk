"""Open archetype catalog (manual demos — not proprietary TKF taxonomy).

TODO(thekingfisher): Load real TKF archetypes when the package is available.
"""

from __future__ import annotations

from typing import Any

# Open families only — string IDs consumable by strategy cards / Coinbase Agents.
OPEN_ARCHETYPES: dict[str, dict[str, Any]] = {
    "mean_reversion": {
        "description": "Trailing z-score fade on close (open demo).",
        "default_symbols": ["BTC-USD", "ETH-USD"],
        "family": "mean_reversion",
    },
    "momentum_breakout": {
        "description": "Prior N-bar high/low breakout with open lag (open demo).",
        "default_symbols": ["BTC-USD", "SOL-USD"],
        "family": "momentum",
    },
    "funding_carry": {
        "description": "Fade synthetic funding sign as a carry proxy (open demo).",
        "default_symbols": ["BTC-PERP", "ETH-PERP"],
        "family": "carry",
    },
    "pairs_zscore": {
        "description": "Causal z-score of close vs pair_close spread (open demo).",
        "default_symbols": ["BTC-USD", "ETH-USD"],
        "family": "pairs",
    },
    "vol_breakout": {
        "description": "ATR-normalized range breakout (open demo).",
        "default_symbols": ["BTC-USD", "SOL-USD"],
        "family": "volatility",
    },
    "basis_fade": {
        "description": "Fade extreme basis/funding combination (open demo).",
        "default_symbols": ["BTC-PERP", "ETH-PERP"],
        "family": "basis",
    },
}


class ArchetypeCatalog:
    """Static open archetype catalog.

    TODO(thekingfisher): Replace with TKF catalog loader.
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

    @staticmethod
    def families() -> dict[str, list[str]]:
        out: dict[str, list[str]] = {}
        for name, meta in OPEN_ARCHETYPES.items():
            fam = str(meta.get("family", "other"))
            out.setdefault(fam, []).append(name)
        for names in out.values():
            names.sort()
        return out
