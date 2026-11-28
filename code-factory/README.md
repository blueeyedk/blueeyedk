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

TheKingFisher is stubbed. See `pipeline/thekingfisher/` and plan doc in Project Context.
