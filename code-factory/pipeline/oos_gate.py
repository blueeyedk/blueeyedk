"""Blind OOS gate: vault unlock, transfer, 2x cost stress, correlation check."""

from __future__ import annotations

from typing import Any, Callable

from .backtest import BacktestEngine
from .ledger import PersistentLedger
from .models import LedgerStatus
from .vault import SealedOOSVault

SignalFn = Callable[[list[dict[str, float]], int, dict[str, Any]], float]


def _series_corr(a: list[float], b: list[float]) -> float:
    n = min(len(a), len(b))
    if n < 2:
        return 0.0
    a = a[:n]
    b = b[:n]
    ma = sum(a) / n
    mb = sum(b) / n
    cov = sum((x - ma) * (y - mb) for x, y in zip(a, b)) / (n - 1)
    va = sum((x - ma) ** 2 for x in a) / (n - 1)
    vb = sum((y - mb) ** 2 for y in b) / (n - 1)
    denom = (va * vb) ** 0.5
    if denom < 1e-12:
        return 0.0
    return cov / denom


class OOSGate:
    """Phase 5 blind evaluation against sealed OOS + transfer fixtures.

    Correlation eligibility remains ledger-PROMOTED only (no live book).
    TODO(thekingfisher): Deep portfolio-risk / live-book adapter when available.
    """

    def __init__(
        self,
        vault: SealedOOSVault,
        ledger: PersistentLedger,
        engine: BacktestEngine | None = None,
        corr_threshold: float = 0.85,
        min_oos_sharpe: float = 0.3,
    ) -> None:
        self.vault = vault
        self.ledger = ledger
        self.engine = engine or BacktestEngine()
        self.corr_threshold = corr_threshold
        self.min_oos_sharpe = min_oos_sharpe

    def run(
        self,
        strategy_id: str,
        signal_fn: SignalFn,
        params: dict[str, Any],
        risk_cfg: dict[str, Any],
    ) -> dict[str, Any]:
        sealed = self.vault.unlock_once(strategy_id)
        oos_bars = sealed["oos_bars"]
        transfer_bars = sealed.get("transfer_bars") or oos_bars

        base = self.engine.run(oos_bars, signal_fn, params, risk_cfg, cost_multiplier=1.0)
        stress = self.engine.run(
            oos_bars, signal_fn, params, risk_cfg, cost_multiplier=2.0
        )
        transfer = self.engine.run(
            transfer_bars, signal_fn, params, risk_cfg, cost_multiplier=1.0
        )

        promoted = self.ledger.list_by_status(LedgerStatus.PROMOTED)
        max_corr = 0.0
        for card in promoted:
            other_curve = card.get("oos_equity_curve") or []
            max_corr = max(
                max_corr, abs(_series_corr(base.get("equity_curve") or [], other_curve))
            )

        corr_ok = max_corr < self.corr_threshold
        sharpe_ok = float(base.get("sharpe", 0.0)) >= self.min_oos_sharpe
        stress_ok = float(stress.get("sharpe", 0.0)) >= self.min_oos_sharpe * 0.5
        transfer_ok = float(transfer.get("sharpe", 0.0)) >= 0.0

        eligible = bool(sharpe_ok and stress_ok and transfer_ok and corr_ok)
        verdict = "PASS" if eligible else "FAIL"
        reasons: list[str] = []
        if not sharpe_ok:
            reasons.append("oos_sharpe")
        if not stress_ok:
            reasons.append("cost_stress")
        if not transfer_ok:
            reasons.append("transfer")
        if not corr_ok:
            reasons.append("correlation")

        return {
            "verdict": verdict,
            "promotion_eligible": eligible,
            "reasons": reasons,
            "oos": {
                "sharpe": base.get("sharpe"),
                "n_trades": base.get("n_trades"),
                "equity": base.get("equity"),
            },
            "stress_2x": {
                "sharpe": stress.get("sharpe"),
                "equity": stress.get("equity"),
            },
            "transfer": {
                "sharpe": transfer.get("sharpe"),
                "equity": transfer.get("equity"),
            },
            "max_corr_vs_promoted": max_corr,
            "oos_trades": base.get("trades") or [],
            "oos_equity_curve": base.get("equity_curve") or [],
        }
