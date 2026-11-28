"""TheKingFisher-shaped interface facade.

Manual open replacements live in sibling modules. Markers remain for a real TKF swap.
TODO(thekingfisher): Point these re-exports at the real package when available.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Sequence

from .archetypes import OPEN_ARCHETYPES, ArchetypeCatalog
from .forensics import ForensicHeuristics
from .signals import bars_to_returns
from .venue import VenueModel

__all__ = [
    "OPEN_ARCHETYPES",
    "ArchetypeCatalog",
    "ForensicHeuristics",
    "SignalContext",
    "VenueModel",
    "bars_to_returns",
]


@dataclass
class SignalContext:
    """Minimal signal context for open demo strategies.

    TODO(thekingfisher): Replace with TKF signal primitives / feature store.
    """

    symbol: str
    bars: Sequence[dict[str, float]]
    params: dict[str, Any]
