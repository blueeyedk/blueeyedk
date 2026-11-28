"""Circular / block bootstrap for forensic MC gates (stdlib only).

Open implementation inspired by Politis–Romano stationary/circular ideas.
We skip the `arch` dependency to keep the sandbox light; swap later if needed.

TODO(thekingfisher): Align thresholds / skip rules with TKF ForensicAuditor.
"""

from __future__ import annotations

import math
import random
from typing import Sequence


def _sharpe_from_returns(rets: Sequence[float], ann_factor: float = 252.0) -> float:
    if len(rets) < 2:
        return 0.0
    mean = sum(rets) / len(rets)
    var = sum((r - mean) ** 2 for r in rets) / max(1, len(rets) - 1)
    std = math.sqrt(var)
    if std < 1e-12:
        return 0.0
    return (mean / std) * math.sqrt(ann_factor)


def circular_block_indices(
    n: int,
    block_size: int,
    rng: random.Random,
) -> list[int]:
    """Sample n indices via circular overlapping blocks."""
    if n <= 0:
        return []
    block_size = max(1, min(block_size, n))
    out: list[int] = []
    while len(out) < n:
        start = rng.randrange(n)
        for k in range(block_size):
            out.append((start + k) % n)
            if len(out) >= n:
                break
    return out


def bootstrap_sharpe_ci(
    returns: Sequence[float],
    n_boot: int = 200,
    block_size: int | None = None,
    alpha: float = 0.05,
    seed: int = 7,
    ann_factor: float = 252.0,
) -> dict[str, float | int | bool]:
    """MC bootstrap Sharpe CI on a return / PnL series.

    Returns lower/upper percentile CI and skip flag when series is too short.
    """
    rets = [float(r) for r in returns]
    n = len(rets)
    if n < 8:
        return {
            "skipped": True,
            "reason": "too_few_observations",
            "n": n,
            "n_boot": 0,
            "point_sharpe": _sharpe_from_returns(rets, ann_factor),
            "ci_low": 0.0,
            "ci_high": 0.0,
            "frac_below_zero": 0.0,
        }

    bs = block_size or max(2, int(math.sqrt(n)))
    rng = random.Random(seed)
    samples: list[float] = []
    for _ in range(n_boot):
        idx = circular_block_indices(n, bs, rng)
        boot = [rets[i] for i in idx]
        samples.append(_sharpe_from_returns(boot, ann_factor))

    samples.sort()
    lo_i = max(0, int(math.floor(alpha / 2 * len(samples))))
    hi_i = min(len(samples) - 1, int(math.ceil((1 - alpha / 2) * len(samples))) - 1)
    frac_below_zero = sum(1 for s in samples if s < 0.0) / len(samples)
    return {
        "skipped": False,
        "reason": "",
        "n": n,
        "n_boot": n_boot,
        "block_size": bs,
        "point_sharpe": _sharpe_from_returns(rets, ann_factor),
        "ci_low": samples[lo_i],
        "ci_high": samples[hi_i],
        "frac_below_zero": frac_below_zero,
    }
