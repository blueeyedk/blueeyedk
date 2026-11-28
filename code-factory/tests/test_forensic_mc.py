"""Tests for MC bootstrap forensic heuristics."""

from __future__ import annotations

from pipeline.forensic import ForensicAuditor
from pipeline.thekingfisher.bootstrap import bootstrap_sharpe_ci, circular_block_indices
from pipeline.thekingfisher.forensics import ForensicHeuristics


def test_circular_block_indices_length() -> None:
    import random

    idx = circular_block_indices(20, block_size=4, rng=random.Random(1))
    assert len(idx) == 20
    assert all(0 <= i < 20 for i in idx)


def test_bootstrap_skips_short_series() -> None:
    result = bootstrap_sharpe_ci([0.1, -0.05, 0.02], n_boot=50)
    assert result["skipped"] is True


def test_bootstrap_ci_on_stable_series() -> None:
    # Mild positive edge
    rets = [0.01 if i % 3 else -0.005 for i in range(40)]
    result = bootstrap_sharpe_ci(rets, n_boot=100, seed=3)
    assert result["skipped"] is False
    assert result["ci_low"] <= result["ci_high"]
    assert result["n_boot"] == 100


def test_forensic_empty_log_hard_flag() -> None:
    scored = ForensicHeuristics().score([])
    assert scored["hard_flag"] is True
    assert "empty_is_log" in scored["reasons"]


def test_forensic_mc_on_fragile_pnl() -> None:
    # Alternating large wins/losses → fragile bootstrap.
    log = [{"pnl": 1.0 if i % 2 == 0 else -0.95, "fee": 0.01, "funding": 0.0} for i in range(30)]
    scored = ForensicHeuristics(n_boot=80, mc_seed=9).score(log)
    assert "mc" in scored
    assert scored["mc"]["skipped"] is False


def test_auditor_kill_on_hard_flag() -> None:
    auditor = ForensicAuditor()
    result = auditor.audit(is_log=[], is_metrics={"sharpe": 1.0})
    assert result["verdict"] == "KILL"
