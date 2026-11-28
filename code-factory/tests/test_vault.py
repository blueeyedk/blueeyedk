"""Tests for SealedOOSVault one-shot lock."""

from __future__ import annotations

from pathlib import Path

import pytest

from pipeline.vault import SealedOOSVault, VaultLockError


def test_unlock_once_then_locked(tmp_path: Path) -> None:
    vault = SealedOOSVault(tmp_path / "vault")
    sid = "strat_demo"
    vault.seal_fixture(sid, {"oos_bars": [{"open": 1.0, "close": 1.1}], "transfer_bars": []})

    first = vault.unlock_once(sid)
    assert "oos_bars" in first
    assert vault.is_locked(sid) is True

    with pytest.raises(VaultLockError):
        vault.unlock_once(sid)


def test_missing_payload_raises(tmp_path: Path) -> None:
    vault = SealedOOSVault(tmp_path / "vault")
    with pytest.raises(FileNotFoundError):
        vault.unlock_once("missing")
