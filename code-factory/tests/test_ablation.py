"""Tests for ablation gate and early kill."""

from __future__ import annotations

from pipeline.ablation import EARLY_KILL_SHARPE, AblationGate


def test_early_kill_when_sharpe_below_threshold() -> None:
    gate = AblationGate()
    result = gate.decide({"sharpe": 0.49, "n_trades": 20}, ablation_remaining=3)
    assert result["decision"] == "KILLED_IS"
    assert result["burn_iteration"] is True
    assert EARLY_KILL_SHARPE == 0.5


def test_keep_when_metrics_acceptable() -> None:
    gate = AblationGate()
    result = gate.decide({"sharpe": 1.2, "n_trades": 10}, ablation_remaining=3)
    assert result["decision"] == "KEEP"


def test_prune_on_regression() -> None:
    gate = AblationGate()
    result = gate.decide(
        {"sharpe": 0.8, "n_trades": 10},
        ablation_remaining=2,
        previous_sharpe=1.5,
    )
    assert result["decision"] == "PRUNE"
    assert result["rollback"] is True
    assert result["ablation_remaining"] == 1


def test_prune_too_few_trades() -> None:
    gate = AblationGate()
    result = gate.decide({"sharpe": 1.0, "n_trades": 1}, ablation_remaining=3)
    assert result["decision"] == "PRUNE"
    assert result["reason"] == "too_few_trades"
