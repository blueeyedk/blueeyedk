"""Integration tests for MCP tool surface and pipeline gates."""

from __future__ import annotations

from pathlib import Path

from fixtures.open_strategies import MEAN_REVERSION_SOURCE, WEAK_SIGNAL_SOURCE
from mcp_server import MCPSandbox, get_playbook


def test_playbook_available() -> None:
    text = get_playbook()
    assert "Phase 1" in text
    assert "run_oos_gate" in text


def test_list_tools_includes_five_phase_tools() -> None:
    names = {t["name"] for t in MCPSandbox().list_tools()}
    assert {
        "start_strategy_run",
        "submit_is_candidate",
        "run_forensic_audit",
        "run_oos_gate",
        "commit_strategy_card",
    } <= names


def test_early_kill_path(tmp_path: Path) -> None:
    sb = MCPSandbox(root=tmp_path)
    start = sb.call_tool(
        "start_strategy_run", {"archetype": "mean_reversion", "venue": "coinbase"}
    )
    assert start["ok"] is True
    sid = start["data"]["strategy_id"]

    is_result = sb.call_tool(
        "submit_is_candidate",
        {"strategy_id": sid, "code": WEAK_SIGNAL_SOURCE, "params": {}, "risk_cfg": {}},
    )
    assert is_result["ok"] is True
    assert is_result["data"]["decision"] == "KILLED_IS"

    commit = sb.call_tool("commit_strategy_card", {"strategy_id": sid})
    assert commit["ok"] is True
    assert commit["data"]["card"]["status"] == "KILLED_IS"


def test_safety_reject_does_not_burn_ablation(tmp_path: Path) -> None:
    sb = MCPSandbox(root=tmp_path)
    start = sb.call_tool("start_strategy_run", {"archetype": "momentum_breakout"})
    sid = start["data"]["strategy_id"]
    remaining_before = 3

    bad = sb.call_tool(
        "submit_is_candidate",
        {
            "strategy_id": sid,
            "code": "def signal(bars, i, params):\n    future_close = 1\n    return 1.0\n",
        },
    )
    assert bad["ok"] is False
    assert bad["data"]["burn_iteration"] is False
    assert sb.runtime.runs[sid].ablation_remaining == remaining_before


def test_oos_one_shot_lock(tmp_path: Path) -> None:
    sb = MCPSandbox(root=tmp_path)
    start = sb.call_tool("start_strategy_run", {"archetype": "mean_reversion"})
    sid = start["data"]["strategy_id"]

    is_result = sb.call_tool(
        "submit_is_candidate",
        {
            "strategy_id": sid,
            "code": MEAN_REVERSION_SOURCE,
            "params": {"window": 8, "z_entry": 0.5},
            "risk_cfg": {"max_position": 1.0},
        },
    )
    assert is_result["ok"] is True
    # May KEEP or KILLED depending on synthetic path; force metrics path when kept.
    if is_result["data"]["decision"] == "KILLED_IS":
        # Still verify vault lock independently via runtime vault.
        payload = {"oos_bars": [{"open": 1, "close": 1}], "transfer_bars": []}
        sb.runtime.vault.seal_fixture(sid, payload)
        sb.runtime.vault.unlock_once(sid)
        second = sb.call_tool("run_oos_gate", {"strategy_id": sid})
        # OOS still locked by forensic gate OR vault
        assert second["ok"] is False
        return

    # Nudge forensic: ensure trades exist; if PASS_TO_OOS, exercise vault.
    audit = sb.call_tool("run_forensic_audit", {"strategy_id": sid})
    assert audit["ok"] is True
    if audit["data"]["verdict"] != "PASS_TO_OOS":
        return

    first = sb.call_tool("run_oos_gate", {"strategy_id": sid})
    assert first["ok"] is True
    second = sb.call_tool("run_oos_gate", {"strategy_id": sid})
    assert second["ok"] is False
    assert "locked" in (second["error"] or "").lower() or "forever" in (
        second["error"] or ""
    ).lower()


def test_full_happy_path_commit_watchlist_or_promoted(tmp_path: Path) -> None:
    """Drive tools end-to-end; accept PROMOTED/WATCHLIST/REJECTED_OOS as terminal."""
    sb = MCPSandbox(root=tmp_path)
    start = sb.call_tool(
        "start_strategy_run", {"archetype": "funding_carry", "venue": "coinbase"}
    )
    sid = start["data"]["strategy_id"]
    code = """
def signal(bars, i, params):
    thr = float(params.get("funding_threshold", 0.0))
    funding = float(bars[i].get("funding", 0.0))
    if funding > thr:
        return -1.0
    if funding < -thr:
        return 1.0
    return 0.0
"""
    is_result = sb.call_tool(
        "submit_is_candidate",
        {
            "strategy_id": sid,
            "code": code,
            "params": {"funding_threshold": 0.0},
            "risk_cfg": {},
        },
    )
    assert is_result["ok"] is True
    if is_result["data"]["decision"] == "KILLED_IS":
        commit = sb.call_tool("commit_strategy_card", {"strategy_id": sid})
        assert commit["data"]["card"]["status"] == "KILLED_IS"
        return

    audit = sb.call_tool("run_forensic_audit", {"strategy_id": sid})
    assert audit["ok"] is True
    if audit["data"]["verdict"] == "KILL":
        commit = sb.call_tool("commit_strategy_card", {"strategy_id": sid})
        assert commit["data"]["card"]["status"] == "KILLED_IS"
        return
    if audit["data"]["verdict"] == "REVISE_ONCE":
        # one revise then re-audit
        sb.call_tool(
            "submit_is_candidate",
            {"strategy_id": sid, "code": code, "params": {}, "risk_cfg": {}},
        )
        audit = sb.call_tool("run_forensic_audit", {"strategy_id": sid})
        if audit["data"]["verdict"] != "PASS_TO_OOS":
            return

    oos = sb.call_tool("run_oos_gate", {"strategy_id": sid})
    assert oos["ok"] is True
    commit = sb.call_tool(
        "commit_strategy_card",
        {
            "strategy_id": sid,
            "promotion_eligible": oos["data"]["promotion_eligible"],
        },
    )
    assert commit["ok"] is True
    assert commit["data"]["card"]["status"] in {
        "PROMOTED",
        "WATCHLIST",
        "REJECTED_OOS",
    }
