"""AST Safety Loader and CausalityGuard stubs/hooks."""

from __future__ import annotations

import ast
from typing import Any


class LookAheadBiasError(ValueError):
    """Raised when strategy code appears to peek at future bars."""


# Names that strongly suggest future-bar access in open demos.
_FUTURE_SHOCK_NAMES = frozenset(
    {
        "future_close",
        "next_close",
        "lookahead",
        "look_ahead",
        "shift_neg",
        "forward_return",
    }
)

_FORBIDDEN_CALLS = frozenset({"eval", "exec", "compile", "__import__", "open"})


class ASTSafetyLoader:
    """Parse and statically reject dangerous / look-ahead patterns.

    Safety failures must NOT burn an ablation iteration.
    """

    def load(self, code: str) -> ast.AST:
        try:
            tree = ast.parse(code, mode="exec")
        except SyntaxError as exc:
            raise SyntaxError(f"AST Safety Loader: syntax error: {exc}") from exc
        self._check_forbidden(tree)
        return tree

    def _check_forbidden(self, tree: ast.AST) -> None:
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                name = self._call_name(node)
                if name in _FORBIDDEN_CALLS:
                    raise SecurityError(
                        f"AST Safety Loader: forbidden call '{name}'"
                    )
            if isinstance(node, ast.Name) and node.id in _FUTURE_SHOCK_NAMES:
                raise LookAheadBiasError(
                    f"CausalityGuard: future-shock name '{node.id}'"
                )
            if isinstance(node, ast.Attribute) and node.attr in _FUTURE_SHOCK_NAMES:
                raise LookAheadBiasError(
                    f"CausalityGuard: future-shock attribute '{node.attr}'"
                )

    @staticmethod
    def _call_name(node: ast.Call) -> str | None:
        if isinstance(node.func, ast.Name):
            return node.func.id
        if isinstance(node.func, ast.Attribute):
            return node.func.attr
        return None


class CausalityGuard:
    """Runtime hook: enforce prefix-only access and open-lag causality.

    TODO(thekingfisher): Align with TKF causality / no-future-shock primitives.
    """

    def __init__(self, open_lag_bars: int = 1) -> None:
        self.open_lag_bars = open_lag_bars

    def assert_prefix(self, index: int, length: int) -> None:
        if index < 0 or index >= length:
            raise LookAheadBiasError(
                f"CausalityGuard: index {index} outside prefix [0, {length})"
            )

    def executable_index(self, bar_index: int) -> int:
        """Map decision bar to executable open after lag."""
        return bar_index + self.open_lag_bars

    def wrap_signal_fn(self, signal_fn: Any) -> Any:
        """Prefix-shock wrapper: signal_fn may only see bars[:i+1]."""

        def guarded(bars: list[dict[str, float]], i: int, params: dict[str, Any]) -> float:
            self.assert_prefix(i, len(bars))
            prefix = bars[: i + 1]
            return float(signal_fn(prefix, i, params))

        return guarded


class SecurityError(Exception):
    """Forbidden construct in strategy source."""
