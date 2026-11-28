"""Persistent ledger under code-factory/ledger/."""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any

from .models import LedgerStatus

VALID_STATUSES = {s.value for s in LedgerStatus if s != LedgerStatus.IN_PROGRESS}
# Allow IN_PROGRESS in the file while a run is active, but terminal cards use the four.
ALL_STATUSES = {s.value for s in LedgerStatus}


class LedgerError(ValueError):
    pass


class PersistentLedger:
    """Stores ledger.json plus per-strategy artifacts."""

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self.path = self.root / "ledger.json"
        self._lock = threading.Lock()
        if not self.path.exists():
            self._write({"strategies": {}})

    def _read(self) -> dict[str, Any]:
        with self.path.open("r", encoding="utf-8") as fh:
            return json.load(fh)

    def _write(self, data: dict[str, Any]) -> None:
        tmp = self.path.with_suffix(".tmp")
        with tmp.open("w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, sort_keys=True)
        tmp.replace(self.path)

    def autopsy_digest(self, limit: int = 5) -> list[dict[str, Any]]:
        with self._lock:
            strategies = self._read().get("strategies", {})
            items = sorted(
                strategies.values(),
                key=lambda s: s.get("updated_at", ""),
                reverse=True,
            )
            out = []
            for item in items[:limit]:
                out.append(
                    {
                        "strategy_id": item.get("strategy_id"),
                        "status": item.get("status"),
                        "archetype": item.get("archetype"),
                        "autopsy": item.get("autopsy"),
                    }
                )
            return out

    def get(self, strategy_id: str) -> dict[str, Any] | None:
        with self._lock:
            return self._read().get("strategies", {}).get(strategy_id)

    def list_by_status(self, status: LedgerStatus | str) -> list[dict[str, Any]]:
        value = status.value if isinstance(status, LedgerStatus) else status
        with self._lock:
            strategies = self._read().get("strategies", {})
            return [s for s in strategies.values() if s.get("status") == value]

    def upsert(self, card: dict[str, Any]) -> dict[str, Any]:
        strategy_id = card.get("strategy_id")
        if not strategy_id:
            raise LedgerError("strategy_id required")
        status = card.get("status")
        if status not in ALL_STATUSES:
            raise LedgerError(
                f"invalid status '{status}'; expected one of {sorted(ALL_STATUSES)}"
            )
        with self._lock:
            data = self._read()
            strategies = data.setdefault("strategies", {})
            previous = strategies.get(strategy_id)
            if previous is not None:
                self._assert_transition(previous.get("status"), status)
            strategies[strategy_id] = card
            self._write(data)
            self._write_artifacts(card)
            return card

    def transition(
        self, strategy_id: str, new_status: LedgerStatus | str, **updates: Any
    ) -> dict[str, Any]:
        value = new_status.value if isinstance(new_status, LedgerStatus) else new_status
        with self._lock:
            data = self._read()
            strategies = data.setdefault("strategies", {})
            card = strategies.get(strategy_id)
            if card is None:
                raise LedgerError(f"unknown strategy_id '{strategy_id}'")
            self._assert_transition(card.get("status"), value)
            card = {**card, **updates, "status": value, "strategy_id": strategy_id}
            strategies[strategy_id] = card
            self._write(data)
            self._write_artifacts(card)
            return card

    def _assert_transition(self, old: str | None, new: str) -> None:
        if old is None or old == new:
            return
        # Terminal statuses cannot move to another terminal except WATCHLIST <-> PROMOTED.
        terminal = VALID_STATUSES
        allowed = {
            LedgerStatus.IN_PROGRESS.value: terminal
            | {LedgerStatus.IN_PROGRESS.value},
            LedgerStatus.WATCHLIST.value: {
                LedgerStatus.PROMOTED.value,
                LedgerStatus.REJECTED_OOS.value,
            },
            LedgerStatus.PROMOTED.value: {LedgerStatus.WATCHLIST.value},
            LedgerStatus.REJECTED_OOS.value: set(),
            LedgerStatus.KILLED_IS.value: set(),
        }
        if new not in allowed.get(old, set()) and new != old:
            raise LedgerError(f"illegal status transition {old} -> {new}")

    def _write_artifacts(self, card: dict[str, Any]) -> None:
        sid = card["strategy_id"]
        folder = self.root / sid
        folder.mkdir(parents=True, exist_ok=True)
        spec = card.get("spec") or f"# {sid}\n\nArchetype: {card.get('archetype')}\n"
        (folder / "spec.md").write_text(spec, encoding="utf-8")
        signal = card.get("signal_code") or card.get("code") or "# signal placeholder\n"
        (folder / "signal.py").write_text(str(signal), encoding="utf-8")
        oos_rows = card.get("oos_trades") or []
        lines = ["bar,pnl,fee,funding"]
        for row in oos_rows:
            lines.append(
                f"{row.get('bar', '')},{row.get('pnl', '')},"
                f"{row.get('fee', '')},{row.get('funding', '')}"
            )
        (folder / "oos_trades.csv").write_text("\n".join(lines) + "\n", encoding="utf-8")
