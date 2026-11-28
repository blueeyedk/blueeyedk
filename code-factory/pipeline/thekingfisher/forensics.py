"""Open forensic heuristics + MC bootstrap (not proprietary TKF ForensicAuditor).

TODO(thekingfisher): Swap for TKF ForensicAuditor product logic when available.
Sizing-inversion and stagnation rules below are documented *open* heuristics.
"""

from __future__ import annotations

from typing import Any

from .bootstrap import bootstrap_sharpe_ci

# Open thresholds (sandbox defaults — not TKF).
OUTLIER_RATIO_HARD = 0.25
MC_CI_LOW_HARD = 0.0
MC_FRAC_BELOW_ZERO_HARD = 0.6
SIZING_STREAK = 3
SIZING_LOSS_MULT = 3.0


class ForensicHeuristics:
    """Phase-4 fragility scoring on IS trade logs."""

    def __init__(
        self,
        n_boot: int = 200,
        mc_seed: int = 7,
        early_kill_sharpe: float = 0.5,
    ) -> None:
        self.n_boot = n_boot
        self.mc_seed = mc_seed
        self.early_kill_sharpe = early_kill_sharpe

    def score(self, is_log: list[dict[str, Any]]) -> dict[str, Any]:
        if not is_log:
            return {
                "hard_flag": True,
                "reasons": ["empty_is_log"],
                "outlier_ratio": 1.0,
                "stagnation": True,
                "sizing_inversion": False,
                "mc": {"skipped": True, "reason": "empty_is_log"},
            }

        pnls = [float(row.get("pnl", 0.0)) for row in is_log]
        abs_pnls = [abs(p) for p in pnls]
        mean_abs = sum(abs_pnls) / len(abs_pnls) if abs_pnls else 0.0
        outliers = sum(1 for p in abs_pnls if mean_abs > 0 and p > 5 * mean_abs)
        outlier_ratio = outliers / len(abs_pnls)

        n = len(pnls)
        third = max(1, n // 3)
        early = sum(pnls[:third])
        late = sum(pnls[-third:])
        stagnation = abs(late) < 0.05 * max(abs(early), 1e-9) and abs(early) > 0

        # Open sizing-inversion heuristic: win streak then oversized loss.
        sizing_inversion = False
        streak = 0
        for p in pnls:
            if p > 0:
                streak += 1
            else:
                if (
                    streak >= SIZING_STREAK
                    and mean_abs > 0
                    and p < -SIZING_LOSS_MULT * mean_abs
                ):
                    sizing_inversion = True
                streak = 0

        # Cost / fee dominance: fees+funding eat most gross when present.
        fees = sum(float(row.get("fee", 0.0)) for row in is_log)
        funding = sum(abs(float(row.get("funding", 0.0))) for row in is_log)
        gross = sum(abs_pnls)
        cost_ratio = (fees + funding) / gross if gross > 1e-12 else 0.0
        cost_dominated = cost_ratio > 0.85 and n >= 5

        mc = bootstrap_sharpe_ci(pnls, n_boot=self.n_boot, seed=self.mc_seed)
        mc_hard = False
        if not mc.get("skipped"):
            if float(mc["ci_low"]) < MC_CI_LOW_HARD:
                mc_hard = True
            if float(mc["frac_below_zero"]) >= MC_FRAC_BELOW_ZERO_HARD:
                mc_hard = True
            if float(mc["point_sharpe"]) < self.early_kill_sharpe and float(
                mc["ci_high"]
            ) < self.early_kill_sharpe:
                mc_hard = True

        hard_flag = (
            outlier_ratio > OUTLIER_RATIO_HARD or sizing_inversion or mc_hard
        )
        reasons: list[str] = []
        if outlier_ratio > OUTLIER_RATIO_HARD:
            reasons.append("outlier_ratio")
        if sizing_inversion:
            reasons.append("sizing_inversion")
        if stagnation:
            reasons.append("stagnation")
        if cost_dominated:
            reasons.append("cost_dominated")
        if mc.get("skipped"):
            reasons.append("mc_skip")
        elif mc_hard:
            reasons.append("mc_boot_fragile")

        return {
            "hard_flag": hard_flag,
            "reasons": reasons,
            "outlier_ratio": outlier_ratio,
            "stagnation": stagnation,
            "sizing_inversion": sizing_inversion,
            "cost_ratio": cost_ratio,
            "cost_dominated": cost_dominated,
            "mc": mc,
        }
