"""In-process orchestration for the five MCP tools."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from fixtures.open_strategies import get_signal_fn
from fixtures.synthetic_bars import make_bars, seal_payload_for, split_is_oos

from .ablation import AblationGate
from .backtest import BacktestEngine
from .forensic import ForensicAuditor
from .ledger import PersistentLedger
from .models import ForensicVerdict, LedgerStatus, StrategyRun, ToolResult
from .oos_gate import OOSGate
from .safety import ASTSafetyLoader, CausalityGuard, LookAheadBiasError, SecurityError
from .thekingfisher.archetypes import ArchetypeCatalog
from .thekingfisher.venue import VenueModel
from .vault import SealedOOSVault, VaultLockError


def _utcnow() -> str:
    return datetime.now(timezone.utc).isoformat()


class PipelineRuntime:
    """Stateful sandbox implementing the 5-phase protocol."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.vault = SealedOOSVault(self.root / "vault")
        self.ledger = PersistentLedger(self.root / "ledger")
        # Coinbase-like Advanced Trade starter-tier defaults (no live API).
        self.venue = VenueModel.coinbase()
        self.engine = BacktestEngine(
            venue=self.venue, causality=CausalityGuard(self.venue.open_lag_bars)
        )
        self.ablation = AblationGate()
        self.forensic = ForensicAuditor()
        self.oos_gate = OOSGate(self.vault, self.ledger, self.engine)
        self.safety = ASTSafetyLoader()
        self.runs: dict[str, StrategyRun] = {}
        self.is_bars: dict[str, list[dict[str, float]]] = {}

    def start_strategy_run(self, archetype: str, venue: str = "coinbase") -> ToolResult:
        try:
            meta = ArchetypeCatalog.resolve(archetype)
        except KeyError as exc:
            return ToolResult(ok=False, error=str(exc))

        strategy_id = f"strat_{uuid.uuid4().hex[:12]}"
        symbols = list(meta["default_symbols"])
        bars = make_bars(n=240, seed=abs(hash(strategy_id)) % (2**31))
        is_bars, oos_bars = split_is_oos(bars)
        self.vault.seal_fixture(strategy_id, seal_payload_for(strategy_id, oos_bars))

        run = StrategyRun(
            strategy_id=strategy_id,
            archetype=archetype,
            venue=venue or "coinbase",
            symbols=symbols,
        )
        self.runs[strategy_id] = run
        self.is_bars[strategy_id] = is_bars

        card = {
            "strategy_id": strategy_id,
            "archetype": archetype,
            "venue": run.venue,
            "symbols": symbols,
            "status": LedgerStatus.IN_PROGRESS.value,
            "updated_at": _utcnow(),
            "autopsy": None,
        }
        self.ledger.upsert(card)

        return ToolResult(
            ok=True,
            data={
                "strategy_id": strategy_id,
                "symbols": symbols,
                "archetype": archetype,
                "venue": run.venue,
                "is_bars_summary": {
                    "n": len(is_bars),
                    "first_open": is_bars[0]["open"],
                    "last_close": is_bars[-1]["close"],
                },
                "past_hypotheses": self.ledger.autopsy_digest(),
                "open_archetypes": ArchetypeCatalog.list_archetypes(),
            },
        )

    def submit_is_candidate(
        self,
        strategy_id: str,
        code: str,
        params: dict[str, Any] | None = None,
        risk_cfg: dict[str, Any] | None = None,
    ) -> ToolResult:
        run = self.runs.get(strategy_id)
        if run is None:
            return ToolResult(ok=False, error=f"unknown strategy_id '{strategy_id}'")
        if run.ablation_remaining <= 0 and run.status == LedgerStatus.KILLED_IS:
            return ToolResult(ok=False, error="ablation budget exhausted / killed")

        params = params or {}
        risk_cfg = risk_cfg or {}

        # AST + causality static checks — do NOT burn iteration on failure.
        try:
            self.safety.load(code)
        except (SyntaxError, LookAheadBiasError, SecurityError) as exc:
            return ToolResult(
                ok=False,
                error=str(exc),
                data={"burn_iteration": False, "safety_reject": True},
            )

        try:
            signal_fn = get_signal_fn(code if "def signal" in code else run.archetype)
            if "def signal" in code:
                signal_fn = get_signal_fn(code)
        except Exception as exc:  # noqa: BLE001 — surface to worker
            return ToolResult(
                ok=False,
                error=f"signal load failed: {exc}",
                data={"burn_iteration": False, "safety_reject": True},
            )

        is_bars = self.is_bars[strategy_id]
        metrics = self.engine.run(is_bars, signal_fn, params, risk_cfg)
        previous = None
        if run.is_metrics:
            previous = float(run.is_metrics.get("sharpe", 0.0))

        decision = self.ablation.decide(
            metrics, run.ablation_remaining, previous_sharpe=previous
        )
        if decision.get("burn_iteration"):
            # AblationGate decrements on PRUNE; KEEP/KILLED also consume one attempt.
            if decision["decision"] in {"KEEP", "KILLED_IS"}:
                run.ablation_remaining = max(0, run.ablation_remaining - 1)
            else:
                run.ablation_remaining = int(decision["ablation_remaining"])
            decision["ablation_remaining"] = run.ablation_remaining

        run.code = code
        run.params = params
        run.risk_cfg = risk_cfg
        run.is_metrics = {
            "sharpe": metrics["sharpe"],
            "equity": metrics["equity"],
            "n_trades": metrics["n_trades"],
            "trades": metrics["trades"],
        }

        if decision["decision"] == "KILLED_IS":
            run.status = LedgerStatus.KILLED_IS
            run.autopsy = decision.get("reason")
            self.ledger.transition(
                strategy_id,
                LedgerStatus.KILLED_IS,
                autopsy=run.autopsy,
                is_metrics={
                    k: run.is_metrics[k] for k in ("sharpe", "equity", "n_trades")
                },
                updated_at=_utcnow(),
                code=code,
            )

        return ToolResult(
            ok=True,
            data={
                "strategy_id": strategy_id,
                "decision": decision["decision"],
                "reason": decision.get("reason"),
                "ablation_remaining": run.ablation_remaining,
                "rollback": bool(decision.get("rollback")),
                "is_metrics": {
                    "sharpe": metrics["sharpe"],
                    "equity": metrics["equity"],
                    "n_trades": metrics["n_trades"],
                },
            },
        )

    def run_forensic_audit(self, strategy_id: str) -> ToolResult:
        run = self.runs.get(strategy_id)
        if run is None:
            return ToolResult(ok=False, error=f"unknown strategy_id '{strategy_id}'")
        if run.status == LedgerStatus.KILLED_IS:
            return ToolResult(ok=False, error="strategy already KILLED_IS")
        if not run.is_metrics:
            return ToolResult(ok=False, error="submit_is_candidate required first")

        result = self.forensic.audit(
            is_log=list(run.is_metrics.get("trades") or []),
            is_metrics=run.is_metrics,
            revise_used=run.forensic_revise_used,
        )
        verdict = ForensicVerdict(result["verdict"])
        run.forensic_verdict = verdict

        if verdict == ForensicVerdict.REVISE_ONCE:
            run.forensic_revise_used = True
        elif verdict == ForensicVerdict.KILL:
            run.status = LedgerStatus.KILLED_IS
            run.autopsy = ",".join(result.get("findings") or [])
            self.ledger.transition(
                strategy_id,
                LedgerStatus.KILLED_IS,
                autopsy=run.autopsy,
                updated_at=_utcnow(),
            )
        elif verdict == ForensicVerdict.PASS_TO_OOS:
            run.oos_unlocked = True
        else:
            exhaustive: ForensicVerdict = verdict
            raise RuntimeError(f"unhandled forensic verdict: {exhaustive}")

        return ToolResult(
            ok=True,
            data={
                "strategy_id": strategy_id,
                "verdict": verdict.value,
                "findings": result.get("findings"),
                "oos_tool_unlocked": run.oos_unlocked,
            },
        )

    def run_oos_gate(self, strategy_id: str) -> ToolResult:
        run = self.runs.get(strategy_id)
        if run is None:
            return ToolResult(ok=False, error=f"unknown strategy_id '{strategy_id}'")
        if not run.oos_unlocked:
            return ToolResult(
                ok=False,
                error="OOS gate locked; run_forensic_audit must PASS_TO_OOS first",
            )
        if run.code is None:
            return ToolResult(ok=False, error="missing candidate code")

        try:
            signal_fn = get_signal_fn(run.code if "def signal" in run.code else run.archetype)
            if "def signal" in (run.code or ""):
                signal_fn = get_signal_fn(run.code)
            result = self.oos_gate.run(
                strategy_id, signal_fn, run.params, run.risk_cfg
            )
        except VaultLockError as exc:
            return ToolResult(ok=False, error=str(exc))
        except Exception as exc:  # noqa: BLE001
            return ToolResult(ok=False, error=str(exc))

        run.oos_completed = True
        run.oos_eligible = bool(result["promotion_eligible"])
        run.oos_metrics = result
        if not run.oos_eligible:
            run.status = LedgerStatus.REJECTED_OOS
            run.autopsy = ",".join(result.get("reasons") or ["oos_fail"])
            self.ledger.transition(
                strategy_id,
                LedgerStatus.REJECTED_OOS,
                autopsy=run.autopsy,
                oos_metrics={
                    k: result[k]
                    for k in ("verdict", "oos", "stress_2x", "transfer")
                    if k in result
                },
                updated_at=_utcnow(),
            )

        return ToolResult(
            ok=True,
            data={
                "strategy_id": strategy_id,
                "verdict": result["verdict"],
                "promotion_eligible": result["promotion_eligible"],
                "reasons": result.get("reasons"),
                "oos": result.get("oos"),
                "stress_2x": result.get("stress_2x"),
                "transfer": result.get("transfer"),
                "max_corr_vs_promoted": result.get("max_corr_vs_promoted"),
            },
        )

    def commit_strategy_card(
        self,
        strategy_id: str,
        promotion_eligible: bool | None = None,
        status: str | None = None,
        notes: str | None = None,
    ) -> ToolResult:
        run = self.runs.get(strategy_id)
        if run is None:
            return ToolResult(ok=False, error=f"unknown strategy_id '{strategy_id}'")

        eligible = (
            run.oos_eligible
            if promotion_eligible is None
            else bool(promotion_eligible)
        )

        if run.status == LedgerStatus.KILLED_IS:
            final = LedgerStatus.KILLED_IS
        elif run.status == LedgerStatus.REJECTED_OOS:
            final = LedgerStatus.REJECTED_OOS
        elif status in {s.value for s in LedgerStatus}:
            final = LedgerStatus(status)
        elif eligible:
            final = LedgerStatus.PROMOTED
        elif run.oos_completed:
            final = LedgerStatus.WATCHLIST
        else:
            return ToolResult(
                ok=False,
                error="cannot commit: complete OOS or provide explicit terminal status",
            )

        oos_trades = []
        oos_curve: list[float] = []
        if run.oos_metrics:
            oos_trades = list(run.oos_metrics.get("oos_trades") or [])
            oos_curve = list(run.oos_metrics.get("oos_equity_curve") or [])

        card = {
            "strategy_id": strategy_id,
            "archetype": run.archetype,
            "venue": run.venue,
            "symbols": run.symbols,
            "status": final.value,
            "promotion_eligible": eligible,
            "notes": notes,
            "autopsy": run.autopsy or notes,
            "updated_at": _utcnow(),
            "code": run.code,
            "signal_code": run.code,
            "spec": (
                f"# {strategy_id}\n\n"
                f"Archetype: {run.archetype}\n"
                f"Venue: {run.venue}\n"
                f"Status: {final.value}\n"
            ),
            "is_metrics": {
                k: run.is_metrics.get(k) for k in ("sharpe", "equity", "n_trades")
            },
            "oos_trades": oos_trades,
            "oos_equity_curve": oos_curve,
        }

        # Use transition when card exists; upsert handles create.
        existing = self.ledger.get(strategy_id)
        if existing is None:
            self.ledger.upsert(card)
        else:
            try:
                self.ledger.transition(strategy_id, final, **{
                    k: v for k, v in card.items() if k != "strategy_id"
                })
            except Exception:
                # Same-status recommit / artifact refresh
                self.ledger.upsert(card)

        run.status = final
        return ToolResult(ok=True, data={"strategy_id": strategy_id, "card": card})
