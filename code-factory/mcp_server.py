#!/usr/bin/env python3
"""MCP Server Sandbox for the 5-phase sealed strategy-vetting pipeline.

Exposes:
  - start_strategy_run
  - submit_is_candidate
  - run_forensic_audit
  - run_oos_gate
  - commit_strategy_card
  - get_playbook

Coinbase Agents plug point: adapt this process over the Agents MCP transport
once Kevin chooses stdio vs HTTP/SSE. No live API keys; synthetic fixtures only.

TODO(thekingfisher): Swap stubbed venue/forensic/archetype seams when available.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from pipeline.runtime import PipelineRuntime

PLAYBOOK_PATH = ROOT / "SKILL.md"


def get_playbook() -> str:
    """Return the Global Skill / 5-phase playbook for LLM worker onboarding."""
    return PLAYBOOK_PATH.read_text(encoding="utf-8")


class MCPSandbox:
    """In-process tool dispatcher (MCP-shaped). Transport adapter TBD."""

    def __init__(self, root: Path | None = None) -> None:
        self.root = Path(root) if root else ROOT
        self.runtime = PipelineRuntime(self.root)

    def list_tools(self) -> list[dict[str, Any]]:
        return [
            {
                "name": "get_playbook",
                "description": "Return SKILL.md 5-phase protocol for self-onboarding.",
                "input_schema": {"type": "object", "properties": {}},
            },
            {
                "name": "start_strategy_run",
                "description": "Phase 1: mint strategy_id, symbols, IS history summary.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "archetype": {"type": "string"},
                        "venue": {"type": "string", "default": "coinbase"},
                    },
                    "required": ["archetype"],
                },
            },
            {
                "name": "submit_is_candidate",
                "description": "Phases 2-3: AST/causality, backtest, ablation/early kill.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "strategy_id": {"type": "string"},
                        "code": {"type": "string"},
                        "params": {"type": "object"},
                        "risk_cfg": {"type": "object"},
                    },
                    "required": ["strategy_id", "code"],
                },
            },
            {
                "name": "run_forensic_audit",
                "description": "Phase 4: forensic audit; may unlock OOS tool.",
                "input_schema": {
                    "type": "object",
                    "properties": {"strategy_id": {"type": "string"}},
                    "required": ["strategy_id"],
                },
            },
            {
                "name": "run_oos_gate",
                "description": "Phase 5: one-shot sealed OOS + stress + correlation.",
                "input_schema": {
                    "type": "object",
                    "properties": {"strategy_id": {"type": "string"}},
                    "required": ["strategy_id"],
                },
            },
            {
                "name": "commit_strategy_card",
                "description": "Persist strategy card to ledger with terminal status.",
                "input_schema": {
                    "type": "object",
                    "properties": {
                        "strategy_id": {"type": "string"},
                        "promotion_eligible": {"type": "boolean"},
                        "status": {"type": "string"},
                        "notes": {"type": "string"},
                    },
                    "required": ["strategy_id"],
                },
            },
        ]

    def call_tool(self, name: str, arguments: dict[str, Any] | None = None) -> dict[str, Any]:
        arguments = arguments or {}
        handlers: dict[str, Callable[..., Any]] = {
            "get_playbook": lambda: {
                "ok": True,
                "data": {"playbook": get_playbook()},
                "error": None,
            },
            "start_strategy_run": lambda: self.runtime.start_strategy_run(
                archetype=arguments["archetype"],
                venue=arguments.get("venue", "coinbase"),
            ).to_dict(),
            "submit_is_candidate": lambda: self.runtime.submit_is_candidate(
                strategy_id=arguments["strategy_id"],
                code=arguments["code"],
                params=arguments.get("params"),
                risk_cfg=arguments.get("risk_cfg"),
            ).to_dict(),
            "run_forensic_audit": lambda: self.runtime.run_forensic_audit(
                strategy_id=arguments["strategy_id"]
            ).to_dict(),
            "run_oos_gate": lambda: self.runtime.run_oos_gate(
                strategy_id=arguments["strategy_id"]
            ).to_dict(),
            "commit_strategy_card": lambda: self.runtime.commit_strategy_card(
                strategy_id=arguments["strategy_id"],
                promotion_eligible=arguments.get("promotion_eligible"),
                status=arguments.get("status"),
                notes=arguments.get("notes"),
            ).to_dict(),
        }
        if name not in handlers:
            return {"ok": False, "data": {}, "error": f"unknown tool '{name}'"}
        return handlers[name]()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="AutomatedTrade MCP sandbox")
    parser.add_argument(
        "--list-tools", action="store_true", help="Print tool catalog as JSON"
    )
    parser.add_argument(
        "--call",
        metavar="TOOL",
        help="Call a tool with --args JSON",
    )
    parser.add_argument(
        "--args",
        default="{}",
        help="JSON object of tool arguments",
    )
    parser.add_argument(
        "--playbook",
        action="store_true",
        help="Print SKILL.md playbook",
    )
    parser.add_argument(
        "--root",
        default=str(ROOT),
        help="Sandbox root (vault + ledger)",
    )
    args = parser.parse_args(argv)

    if args.playbook:
        sys.stdout.write(get_playbook())
        return 0

    sandbox = MCPSandbox(root=Path(args.root))
    if args.list_tools:
        json.dump(sandbox.list_tools(), sys.stdout, indent=2)
        sys.stdout.write("\n")
        return 0

    if args.call:
        result = sandbox.call_tool(args.call, json.loads(args.args))
        json.dump(result, sys.stdout, indent=2)
        sys.stdout.write("\n")
        return 0 if result.get("ok") else 1

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
