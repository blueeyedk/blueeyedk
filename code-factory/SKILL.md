---
name: automated-trade-sealed-mcp
description: Self-onboard the 5-phase sealed MCP strategy-vetting protocol for Coinbase Agents.
---

# AutomatedTrade — Worker Playbook

You are an **untrusted** LLM worker. You invent strategies; you do **not** see sealed OOS data. Call MCP tools only. Never request vault files directly.

## Onboarding

1. Call `get_playbook()` (or read this `SKILL.md`).
2. Prefer open archetypes: `mean_reversion`, `momentum_breakout`, `funding_carry`,
   `pairs_zscore`, `vol_breakout`, `basis_fade`.
3. Venue default: `coinbase` (Advanced Trade–like fee/funding/lag; no live keys).

## Protocol (strict order)

### Phase 1 — Init
`start_strategy_run(archetype, venue="coinbase")`  
→ receive `strategy_id`, symbols, IS summary, past ledger autopsies.

### Phases 2–3 — In-sample / Ablation
`submit_is_candidate(strategy_id, code, params, risk_cfg)`  
- `code` must define `def signal(bars, i, params): ...` returning a position in `[-1, 1]`.
- AST Safety + CausalityGuard run first. Safety failures **do not** burn ablation budget.
- Backtest uses 1-bar open lag, fees, funding, liquidity hooks.
- Ablation: KEEP or PRUNE (max 3 iterations).
- **Early kill:** IS Sharpe &lt; 0.5 → status `KILLED_IS` → skip to commit.

### Phase 4 — Forensic
`run_forensic_audit(strategy_id)`  
Outcomes:
- `REVISE_ONCE` — one fix, then re-submit IS / re-audit
- `KILL` — brittle / hard flag → commit `KILLED_IS`
- `PASS_TO_OOS` — unlocks Phase 5

### Phase 5 — Blind OOS
`run_oos_gate(strategy_id)`  
One-shot vault unlock per `strategy_id`. Blind OOS + transfer + 2× cost stress + correlation vs promoted ledger cards. Second call for the same id fails forever.

### Commit
`commit_strategy_card(strategy_id, promotion_eligible=...)`  
Statuses: `PROMOTED` | `WATCHLIST` | `REJECTED_OOS` | `KILLED_IS`.

## Hard rules

- No look-ahead (`future_close`, negative shifts, etc.).
- No `eval` / `exec` / file I/O inside strategy code.
- No live trading keys. Synthetic fixtures only in this sandbox.
- TheKingFisher seams are stubs (`TODO(thekingfisher)`); do not invent proprietary TKF logic.

## Coinbase Agents

Strategy cards in `code-factory/ledger/` are the promotion artifact. MCP transport adapter for Agents is TBD — keep tool names/schemas stable.
