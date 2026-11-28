"""Ablation gate and early kill (IS Sharpe < 0.5)."""

from __future__ import annotations

from typing import Any

from .models import AblationDecision

EARLY_KILL_SHARPE = 0.5
MAX_ABLATION_ITERS = 3


class AblationGate:
    """Automated KEEP/PRUNE with max iterations and early kill."""

    def __init__(
        self,
        early_kill_sharpe: float = EARLY_KILL_SHARPE,
        max_iters: int = MAX_ABLATION_ITERS,
    ) -> None:
        self.early_kill_sharpe = early_kill_sharpe
        self.max_iters = max_iters

    def decide(
        self,
        is_metrics: dict[str, Any],
        ablation_remaining: int,
        previous_sharpe: float | None = None,
    ) -> dict[str, Any]:
        sharpe = float(is_metrics.get("sharpe", 0.0))
        n_trades = int(is_metrics.get("n_trades", 0))

        if sharpe < self.early_kill_sharpe:
            return {
                "decision": AblationDecision.KILLED_IS.value,
                "reason": f"IS Sharpe {sharpe:.4f} < {self.early_kill_sharpe}",
                "ablation_remaining": ablation_remaining,
                "burn_iteration": True,
            }

        if n_trades < 3:
            return self._prune_or_exhaust(
                ablation_remaining,
                reason="too_few_trades",
                sharpe=sharpe,
            )

        # KEEP if sharpe improved or first strong candidate.
        if previous_sharpe is None or sharpe >= previous_sharpe:
            return {
                "decision": AblationDecision.KEEP.value,
                "reason": "metrics_acceptable",
                "ablation_remaining": ablation_remaining,
                "burn_iteration": True,
            }

        return self._prune_or_exhaust(
            ablation_remaining,
            reason="sharpe_regressed",
            sharpe=sharpe,
        )

    def _prune_or_exhaust(
        self,
        ablation_remaining: int,
        reason: str,
        sharpe: float,
    ) -> dict[str, Any]:
        remaining = max(0, ablation_remaining - 1)
        if remaining <= 0 and sharpe < self.early_kill_sharpe:
            decision = AblationDecision.KILLED_IS.value
        elif remaining <= 0:
            decision = AblationDecision.PRUNE.value
        else:
            decision = AblationDecision.PRUNE.value
        return {
            "decision": decision,
            "reason": reason,
            "ablation_remaining": remaining,
            "burn_iteration": True,
            "rollback": True,
        }
