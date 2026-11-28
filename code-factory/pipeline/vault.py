"""SealedOOSVault — one-shot lock per strategy id (local sandbox path)."""

from __future__ import annotations

import json
import threading
from pathlib import Path
from typing import Any


class VaultLockError(RuntimeError):
    """Raised when OOS data is requested after the one-shot lock is spent."""


class SealedOOSVault:
    """Persisted one-shot unlock per strategy_id.

    Diagram maps to ~/quant_vault; sandbox uses code-factory/vault/.
    """

    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)
        self._locks_path = self.root / "locks.json"
        self._data_dir = self.root / "oos"
        self._data_dir.mkdir(parents=True, exist_ok=True)
        self._lock = threading.Lock()
        if not self._locks_path.exists():
            self._write_locks({})

    def _read_locks(self) -> dict[str, Any]:
        with self._locks_path.open("r", encoding="utf-8") as fh:
            return json.load(fh)

    def _write_locks(self, data: dict[str, Any]) -> None:
        tmp = self._locks_path.with_suffix(".tmp")
        with tmp.open("w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2, sort_keys=True)
        tmp.replace(self._locks_path)

    def is_locked(self, strategy_id: str) -> bool:
        with self._lock:
            return bool(self._read_locks().get(strategy_id, {}).get("locked"))

    def seal_fixture(self, strategy_id: str, payload: dict[str, Any]) -> Path:
        """Write sealed OOS payload for a strategy (fixture/bootstrap only)."""
        path = self._data_dir / f"{strategy_id}.json"
        with path.open("w", encoding="utf-8") as fh:
            json.dump(payload, fh)
        return path

    def unlock_once(self, strategy_id: str) -> dict[str, Any]:
        """Return sealed OOS payload exactly once; then lock forever for that id."""
        with self._lock:
            locks = self._read_locks()
            entry = locks.get(strategy_id, {})
            if entry.get("locked"):
                raise VaultLockError(
                    f"SealedOOSVault: strategy_id '{strategy_id}' already unlocked; "
                    "locked forever"
                )
            path = self._data_dir / f"{strategy_id}.json"
            if not path.exists():
                raise FileNotFoundError(
                    f"SealedOOSVault: no sealed payload for '{strategy_id}'"
                )
            with path.open("r", encoding="utf-8") as fh:
                payload = json.load(fh)
            locks[strategy_id] = {"locked": True, "unlock_count": 1}
            self._write_locks(locks)
            return payload
