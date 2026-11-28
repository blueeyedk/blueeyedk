"""Shared types for the sealed strategy-vetting pipeline."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from enum import Enum
from typing import Any


class LedgerStatus(str, Enum):
    PROMOTED = "PROMOTED"
    WATCHLIST = "WATCHLIST"
    REJECTED_OOS = "REJECTED_OOS"
    KILLED_IS = "KILLED_IS"
    IN_PROGRESS = "IN_PROGRESS"


class ForensicVerdict(str, Enum):
    REVISE_ONCE = "REVISE_ONCE"
    KILL = "KILL"
    PASS_TO_OOS = "PASS_TO_OOS"


class AblationDecision(str, Enum):
    KEEP = "KEEP"
    PRUNE = "PRUNE"
    KILLED_IS = "KILLED_IS"


@dataclass
class ToolResult:
    ok: bool
    data: dict[str, Any] = field(default_factory=dict)
    error: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {"ok": self.ok, "data": self.data, "error": self.error}


@dataclass
class StrategyRun:
    strategy_id: str
    archetype: str
    venue: str
    symbols: list[str]
    ablation_remaining: int = 3
    forensic_verdict: ForensicVerdict | None = None
    forensic_revise_used: bool = False
    oos_unlocked: bool = False
    oos_completed: bool = False
    oos_eligible: bool | None = None
    status: LedgerStatus = LedgerStatus.IN_PROGRESS
    is_metrics: dict[str, Any] = field(default_factory=dict)
    oos_metrics: dict[str, Any] = field(default_factory=dict)
    code: str | None = None
    params: dict[str, Any] = field(default_factory=dict)
    risk_cfg: dict[str, Any] = field(default_factory=dict)
    autopsy: str | None = None

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["status"] = self.status.value
        if self.forensic_verdict is not None:
            payload["forensic_verdict"] = self.forensic_verdict.value
        else:
            payload["forensic_verdict"] = None
        return payload
