"""Open demo strategies (not proprietary TheKingFisher logic)."""

from __future__ import annotations

from typing import Any, Callable

SignalFn = Callable[[list[dict[str, float]], int, dict[str, Any]], float]


def mean_reversion_signal(
    bars: list[dict[str, float]], i: int, params: dict[str, Any]
) -> float:
    window = int(params.get("window", 10))
    z_entry = float(params.get("z_entry", 1.0))
    if i < window:
        return 0.0
    closes = [float(b["close"]) for b in bars[i - window + 1 : i + 1]]
    mean = sum(closes) / len(closes)
    var = sum((c - mean) ** 2 for c in closes) / max(1, len(closes) - 1)
    std = var**0.5
    if std < 1e-12:
        return 0.0
    z = (closes[-1] - mean) / std
    if z > z_entry:
        return -1.0
    if z < -z_entry:
        return 1.0
    return 0.0


def momentum_breakout_signal(
    bars: list[dict[str, float]], i: int, params: dict[str, Any]
) -> float:
    lookback = int(params.get("lookback", 12))
    if i < lookback:
        return 0.0
    highs = [float(b["high"]) for b in bars[i - lookback : i]]
    prior_high = max(highs)
    if float(bars[i]["close"]) > prior_high:
        return 1.0
    lows = [float(b["low"]) for b in bars[i - lookback : i]]
    prior_low = min(lows)
    if float(bars[i]["close"]) < prior_low:
        return -1.0
    return 0.0


def funding_carry_signal(
    bars: list[dict[str, float]], i: int, params: dict[str, Any]
) -> float:
    thr = float(params.get("funding_threshold", 0.0))
    funding = float(bars[i].get("funding", 0.0))
    if funding > thr:
        return -1.0  # fade positive funding (open demo heuristic)
    if funding < -thr:
        return 1.0
    return 0.0


STRATEGY_LIBRARY: dict[str, SignalFn] = {
    "mean_reversion": mean_reversion_signal,
    "momentum_breakout": momentum_breakout_signal,
    "funding_carry": funding_carry_signal,
}


def get_signal_fn(name_or_code: str) -> SignalFn:
    """Resolve a library name or a tiny sandboxed signal source.

    Preferred path: archetype library name.
    Alternate: code defining `def signal(bars, i, params): ...`
    """
    if name_or_code in STRATEGY_LIBRARY:
        return STRATEGY_LIBRARY[name_or_code]

    # Restricted exec for demo candidate submissions (AST already gated by caller).
    glb: dict[str, Any] = {}
    loc: dict[str, Any] = {}
    exec(name_or_code, glb, loc)  # noqa: S102 — intentional sandbox for vetted AST
    fn = loc.get("signal") or glb.get("signal")
    if not callable(fn):
        raise ValueError("strategy code must define signal(bars, i, params)")
    return fn  # type: ignore[return-value]


# Example candidate source strings for workers / tests.
MEAN_REVERSION_SOURCE = '''
def signal(bars, i, params):
    window = int(params.get("window", 10))
    z_entry = float(params.get("z_entry", 1.0))
    if i < window:
        return 0.0
    closes = [float(b["close"]) for b in bars[i - window + 1 : i + 1]]
    mean = sum(closes) / len(closes)
    var = sum((c - mean) ** 2 for c in closes) / max(1, len(closes) - 1)
    std = var ** 0.5
    if std < 1e-12:
        return 0.0
    z = (closes[-1] - mean) / std
    if z > z_entry:
        return -1.0
    if z < -z_entry:
        return 1.0
    return 0.0
'''

WEAK_SIGNAL_SOURCE = '''
def signal(bars, i, params):
    return 0.0
'''

LOOKAHEAD_SOURCE = '''
def signal(bars, i, params):
    future_close = bars[i]["close"]
    return 1.0 if future_close else 0.0
'''
