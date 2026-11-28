"""Causal feature / signal primitives (open helpers, not proprietary TKF).

TODO(thekingfisher): Replace with TKF signal library when available.
All helpers must operate on a causal prefix (bars[:i+1] / closes through i).
"""

from __future__ import annotations

import math
from typing import Sequence


def bars_to_returns(closes: Sequence[float]) -> list[float]:
    """Close-to-close simple returns."""
    if len(closes) < 2:
        return []
    out: list[float] = []
    for i in range(1, len(closes)):
        prev = closes[i - 1]
        out.append(0.0 if prev == 0 else (closes[i] - prev) / prev)
    return out


def log_returns(closes: Sequence[float]) -> list[float]:
    if len(closes) < 2:
        return []
    out: list[float] = []
    for i in range(1, len(closes)):
        prev = closes[i - 1]
        cur = closes[i]
        if prev <= 0 or cur <= 0:
            out.append(0.0)
        else:
            out.append(math.log(cur / prev))
    return out


def rolling_mean(values: Sequence[float], window: int) -> float | None:
    if window <= 0 or len(values) < window:
        return None
    chunk = values[-window:]
    return sum(chunk) / window


def rolling_std(values: Sequence[float], window: int, ddof: int = 1) -> float | None:
    if window <= 0 or len(values) < window:
        return None
    chunk = values[-window:]
    mean = sum(chunk) / window
    denom = max(1, window - ddof)
    var = sum((v - mean) ** 2 for v in chunk) / denom
    return math.sqrt(var)


def rolling_zscore(values: Sequence[float], window: int) -> float | None:
    """Z-score of the last value vs the trailing window (includes last)."""
    mean = rolling_mean(values, window)
    std = rolling_std(values, window)
    if mean is None or std is None or std < 1e-12:
        return None
    return (values[-1] - mean) / std


def prior_high(highs: Sequence[float], lookback: int) -> float | None:
    """Max of the *previous* lookback highs (excludes the current bar)."""
    if lookback <= 0 or len(highs) < lookback + 1:
        return None
    return max(highs[-(lookback + 1) : -1])


def prior_low(lows: Sequence[float], lookback: int) -> float | None:
    """Min of the *previous* lookback lows (excludes the current bar)."""
    if lookback <= 0 or len(lows) < lookback + 1:
        return None
    return min(lows[-(lookback + 1) : -1])


def true_range(bar: dict[str, float], prev_close: float | None) -> float:
    high = float(bar["high"])
    low = float(bar["low"])
    if prev_close is None:
        return max(0.0, high - low)
    return max(high - low, abs(high - prev_close), abs(low - prev_close))


def atr(
    bars: Sequence[dict[str, float]], window: int
) -> float | None:
    """Average true range over the trailing window ending at the last bar."""
    if window <= 0 or len(bars) < window:
        return None
    trs: list[float] = []
    start = len(bars) - window
    for j in range(start, len(bars)):
        prev_close = float(bars[j - 1]["close"]) if j > 0 else None
        trs.append(true_range(bars[j], prev_close))
    return sum(trs) / window


def funding_sign(funding: float, threshold: float = 0.0) -> float:
    """+1 / -1 / 0 from funding vs threshold (open carry heuristic)."""
    if funding > threshold:
        return -1.0
    if funding < -threshold:
        return 1.0
    return 0.0


def spread_zscore(
    a: Sequence[float], b: Sequence[float], window: int
) -> float | None:
    """Causal z-score of a-b over a trailing window (pairs helper)."""
    n = min(len(a), len(b))
    if n < window or window <= 0:
        return None
    spread = [a[i] - b[i] for i in range(n)]
    return rolling_zscore(spread, window)
