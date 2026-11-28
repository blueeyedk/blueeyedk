"""ForensicAuditor — Phase 4 gate on IS logs."""

from __future__ import annotations

from typing import Any

from .models import ForensicVerdict
from .thekingfisher.forensics import ForensicHeuristics

# Soft findings allow REVISE_ONCE; hard flags kill.
_SOFT_REASONS = frozenset({"stagnation", "cost_dominated", "mc_skip"})


class ForensicAuditor:
    """Analyze IS trade log for fragility before OOS unlock.

    Uses in-repo MC bootstrap + open heuristics.
    TODO(thekingfisher): Swap heuristics for TKF ForensicAuditor product.
    """

    def __init__(self, heuristics: ForensicHeuristics | None = None) -> None:
        self.heuristics = heuristics or ForensicHeuristics()

    def audit(
        self,
        is_log: list[dict[str, Any]],
        is_metrics: dict[str, Any],
        revise_used: bool = False,
    ) -> dict[str, Any]:
        scored = self.heuristics.score(is_log)
        sharpe = float(is_metrics.get("sharpe", 0.0))
        findings = list(scored.get("reasons") or [])

        if scored.get("hard_flag"):
            return {
                "verdict": ForensicVerdict.KILL.value,
                "findings": findings or ["hard_flag"],
                "detail": scored,
            }

        soft = [r for r in findings if r in _SOFT_REASONS]
        if soft and not revise_used:
            return {
                "verdict": ForensicVerdict.REVISE_ONCE.value,
                "findings": soft,
                "detail": scored,
            }

        if soft and revise_used:
            return {
                "verdict": ForensicVerdict.KILL.value,
                "findings": soft + ["revise_exhausted"],
                "detail": scored,
            }

        if sharpe < 0.5:
            return {
                "verdict": ForensicVerdict.KILL.value,
                "findings": ["sharpe_below_threshold"],
                "detail": scored,
            }

        return {
            "verdict": ForensicVerdict.PASS_TO_OOS.value,
            "findings": findings,
            "detail": scored,
        }
