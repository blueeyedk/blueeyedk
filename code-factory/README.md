# code-factory — AutomatedTrade sealed MCP sandbox

5-phase strategy-vetting pipeline for Coinbase Agents. Portfolio Next.js app is untouched.

## Quick start

```bash
cd code-factory
python -m pip install -r requirements.txt
python -m pytest tests/ -q
python mcp_server.py --list-tools
python mcp_server.py --playbook
```

## Layout

- `mcp_server.py` — MCP-shaped tool surface
- `pipeline/` — safety, backtest, ablation, forensic, OOS, vault, ledger, TKF stubs
- `fixtures/` — synthetic bars + open demo strategies
- `vault/` — local SealedOOSVault (sandbox stand-in for `~/quant_vault`)
- `ledger/` — persistent strategy cards
- `SKILL.md` — Global Skill / worker playbook
- `tests/` — unit tests for gates, vault lock, ledger transitions

## Note

TheKingFisher private package is unavailable. Open seam replacements live under
`pipeline/thekingfisher/` (archetypes, causal signals, MC forensic, Coinbase-like
venue). Correlation vs live book remains ledger-`PROMOTED` only. See Project
Context plan + `tkf-stub-replacements.md`.
