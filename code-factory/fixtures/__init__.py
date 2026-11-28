"""Synthetic fixtures for gate demonstrations (no live market data)."""

from .synthetic_bars import make_bars, split_is_oos
from .open_strategies import STRATEGY_LIBRARY, get_signal_fn

__all__ = ["make_bars", "split_is_oos", "STRATEGY_LIBRARY", "get_signal_fn"]
