"""Tests for AST Safety Loader and CausalityGuard."""

from __future__ import annotations

import pytest

from fixtures.open_strategies import LOOKAHEAD_SOURCE, MEAN_REVERSION_SOURCE
from pipeline.safety import (
    ASTSafetyLoader,
    CausalityGuard,
    LookAheadBiasError,
    SecurityError,
)


def test_accepts_clean_strategy() -> None:
    tree = ASTSafetyLoader().load(MEAN_REVERSION_SOURCE)
    assert tree is not None


def test_rejects_lookahead_name() -> None:
    with pytest.raises(LookAheadBiasError):
        ASTSafetyLoader().load(LOOKAHEAD_SOURCE)


def test_rejects_eval() -> None:
    with pytest.raises(SecurityError):
        ASTSafetyLoader().load("def signal(bars, i, params):\n    return eval('1')\n")


def test_causality_prefix_guard() -> None:
    guard = CausalityGuard(open_lag_bars=1)
    with pytest.raises(LookAheadBiasError):
        guard.assert_prefix(5, 3)
    assert guard.executable_index(4) == 5
