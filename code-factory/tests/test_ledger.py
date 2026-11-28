"""Tests for persistent ledger status transitions."""

from __future__ import annotations

from pathlib import Path

import pytest

from pipeline.ledger import LedgerError, PersistentLedger
from pipeline.models import LedgerStatus


def _card(sid: str, status: str) -> dict:
    return {
        "strategy_id": sid,
        "archetype": "mean_reversion",
        "status": status,
        "updated_at": "2026-11-28T00:00:00+00:00",
        "code": "def signal(bars, i, params): return 0.0\n",
        "oos_trades": [{"bar": 1, "pnl": 0.1, "fee": 0.0, "funding": 0.0}],
    }


def test_upsert_and_artifacts(tmp_path: Path) -> None:
    ledger = PersistentLedger(tmp_path / "ledger")
    card = _card("s1", LedgerStatus.IN_PROGRESS.value)
    ledger.upsert(card)
    assert ledger.get("s1")["status"] == "IN_PROGRESS"
    assert (tmp_path / "ledger" / "s1" / "spec.md").exists()
    assert (tmp_path / "ledger" / "s1" / "signal.py").exists()
    assert (tmp_path / "ledger" / "s1" / "oos_trades.csv").exists()


def test_transition_in_progress_to_killed(tmp_path: Path) -> None:
    ledger = PersistentLedger(tmp_path / "ledger")
    ledger.upsert(_card("s2", LedgerStatus.IN_PROGRESS.value))
    updated = ledger.transition("s2", LedgerStatus.KILLED_IS, autopsy="sharpe")
    assert updated["status"] == "KILLED_IS"


def test_illegal_transition_from_killed(tmp_path: Path) -> None:
    ledger = PersistentLedger(tmp_path / "ledger")
    ledger.upsert(_card("s3", LedgerStatus.KILLED_IS.value))
    with pytest.raises(LedgerError):
        ledger.transition("s3", LedgerStatus.PROMOTED)


def test_watchlist_to_promoted(tmp_path: Path) -> None:
    ledger = PersistentLedger(tmp_path / "ledger")
    ledger.upsert(_card("s4", LedgerStatus.IN_PROGRESS.value))
    ledger.transition("s4", LedgerStatus.WATCHLIST)
    promoted = ledger.transition("s4", LedgerStatus.PROMOTED)
    assert promoted["status"] == "PROMOTED"
    assert len(ledger.list_by_status(LedgerStatus.PROMOTED)) == 1


def test_rejected_oos_is_terminal(tmp_path: Path) -> None:
    ledger = PersistentLedger(tmp_path / "ledger")
    ledger.upsert(_card("s5", LedgerStatus.IN_PROGRESS.value))
    ledger.transition("s5", LedgerStatus.REJECTED_OOS)
    with pytest.raises(LedgerError):
        ledger.transition("s5", LedgerStatus.WATCHLIST)
