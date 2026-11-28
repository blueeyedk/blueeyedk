"""BacktestEngine with fee / funding / lag hooks (synthetic data OK)."""

from __future__ import annotations

import math
from typing import Any, Callable

from .safety import CausalityGuard
from .thekingfisher.venue import VenueModel


SignalFn = Callable[[list[dict[str, float]], int, dict[str, Any]], float]


class BacktestEngine:
    """In-sample / OOS backtester with open lag, fees, funding, liquidity hooks.

    TODO(thekingfisher): Replace with TKF venue / execution engine when available.
    Live Coinbase (`coinbase-advanced-py`) deferred — synthetic fee model only.
    """

    def __init__(
        self,
        venue: VenueModel | None = None,
        causality: CausalityGuard | None = None,
    ) -> None:
        self.venue = venue or VenueModel.coinbase()
        self.causality = causality or CausalityGuard(
            open_lag_bars=self.venue.open_lag_bars
        )

    def run(
        self,
        bars: list[dict[str, float]],
        signal_fn: SignalFn,
        params: dict[str, Any] | None = None,
        risk_cfg: dict[str, Any] | None = None,
        cost_multiplier: float = 1.0,
    ) -> dict[str, Any]:
        params = params or {}
        risk_cfg = risk_cfg or {}
        max_pos = float(risk_cfg.get("max_position", 1.0))
        liquidity_cap = float(risk_cfg.get("liquidity_cap", 1.0))

        guarded = self.causality.wrap_signal_fn(signal_fn)
        lag = self.venue.open_lag_bars
        position = 0.0
        equity = 0.0
        trades: list[dict[str, Any]] = []
        equity_curve: list[float] = []
        fee_rate = self.venue.trade_fee_rate(cost_multiplier)

        for i in range(len(bars) - lag - 1):
            raw = guarded(bars, i, params)
            target = max(-max_pos, min(max_pos, raw))
            target = max(-liquidity_cap, min(liquidity_cap, target))
            exec_i = self.causality.executable_index(i)
            if exec_i >= len(bars) - 1:
                break

            open_px = float(bars[exec_i]["open"])
            next_open = float(bars[exec_i + 1]["open"])
            if open_px <= 0 or next_open <= 0:
                continue

            delta = target - position
            fee = abs(delta) * fee_rate  # unit notional; fee_rate includes slippage
            # Mark-to-open path with open lag already applied via exec_i.
            ret = (next_open - open_px) / open_px
            funding = self.venue.funding_payment(
                position, bars[exec_i], cost_multiplier=cost_multiplier
            )
            pnl = position * ret - fee - funding
            equity += pnl
            if abs(delta) > 1e-12:
                trades.append(
                    {
                        "bar": exec_i,
                        "delta": delta,
                        "position": target,
                        "pnl": pnl,
                        "fee": fee,
                        "funding": funding,
                    }
                )
            position = target
            equity_curve.append(equity)

        sharpe = self._sharpe(equity_curve)
        return {
            "sharpe": sharpe,
            "equity": equity,
            "n_trades": len(trades),
            "trades": trades,
            "equity_curve": equity_curve,
            "cost_multiplier": cost_multiplier,
            "venue": self.venue.to_dict(),
        }

    @staticmethod
    def _sharpe(equity_curve: list[float]) -> float:
        if len(equity_curve) < 2:
            return 0.0
        rets = [
            equity_curve[i] - equity_curve[i - 1] for i in range(1, len(equity_curve))
        ]
        mean = sum(rets) / len(rets)
        var = sum((r - mean) ** 2 for r in rets) / max(1, len(rets) - 1)
        std = math.sqrt(var)
        if std < 1e-12:
            return 0.0
        # Annualization proxy for synthetic bars (~252 sessions).
        return (mean / std) * math.sqrt(252.0)
