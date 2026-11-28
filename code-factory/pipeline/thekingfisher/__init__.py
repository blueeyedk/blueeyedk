"""TheKingFisher seam package — open replacements + TODO(thekingfisher) swap points."""

from .archetypes import OPEN_ARCHETYPES, ArchetypeCatalog
from .forensics import ForensicHeuristics
from .interfaces import SignalContext
from .signals import (
    atr,
    bars_to_returns,
    funding_sign,
    prior_high,
    prior_low,
    rolling_zscore,
    spread_zscore,
)
from .venue import COINBASE_FEE_TIERS, VenueModel

__all__ = [
    "OPEN_ARCHETYPES",
    "ArchetypeCatalog",
    "COINBASE_FEE_TIERS",
    "ForensicHeuristics",
    "SignalContext",
    "VenueModel",
    "atr",
    "bars_to_returns",
    "funding_sign",
    "prior_high",
    "prior_low",
    "rolling_zscore",
    "spread_zscore",
]
