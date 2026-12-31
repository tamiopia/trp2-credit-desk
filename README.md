# TRP2 Week 4: The Credit Desk

The program that runs Debre Selam Bank's business credit desk for a quarter in Sim Hours. Each
week it reads the desk, every borrower's file and statement, the handbook, closed files and market
page; works out the numbers in code; asks a model to judge one borrower at a time; fits the
answers to the desk's funds; checks every move against the central bank's cap and the desk's own
rules; holds large or unclear moves for a person; and sends the limits, security requests, two
officer visits and, in weeks 2, 6 and 10, the outlooks. Everything it decided is in `runs/<run_id>/`.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env                                    # GROQ_API_KEY, the relay URL and key, Langfuse keys
pytest                                                  # 44 tests, no network or key needed

credit-desk local --seed 1 --no-model                   # one quarter on the local fake desk
python -m replay.bench --seeds 1 2 3 --label my-change  # before/after numbers for a change
credit-desk preflight                                   # before a run: env, config, model, relay
credit-desk run                                         # the desk for Sim Hours (relay worker)
credit-desk check-tools runs/<run_id>                   # after the first run: the run's tools vs the desk's calls
python scripts/run_summary.py runs/<run_id>             # what a run decided, week by week
python scripts/control_room.py runs/<run_id>            # read-only page: runs/<run_id>/control-room.html
```

For a Sim Hours run: register the endpoint under My agents → Endpoints, start `credit-desk run`,
pass Check health and Check contract, then start a run. Keep the process running for the whole
run (about 62 minutes for a graded run).

## What answered the runs, and which parts took part

| Part | Folder | Model or code | Writes per week |
|------|--------|---------------|-----------------|
| Front door (operator@1.0.0) + relay | `intake/frontdoor.py`, `intake/relay.py` | code | `steps.jsonl` |
| Tick ledger | `intake/node.py` | code (SQLite) | `steps.jsonl` (intake) |
| Desk tools | `tools/` | code | `tools-list.json`, every call in `steps.jsonl` |
| Reader + fact builder | `facts/` | code; officer notes by a small model | `week-NN/raw/`, `facts.json` |
| Reconciler | `reconciler/` | code | `reconciler.json` |
| Chains and groups | `chains/` | code | `chains.json` |
| Zombie detector | `zombie/` | code | `zombie.json` |
| Judge | `judge/` | model (Groq `openai/gpt-oss-120b`), code hold as fallback | `judge.json` |
| Allocator | `allocator/` | code | `allocator.json` |
| Guard | `guard/` | code, rules in `config/policy.yaml` | `guard.json`, `guard.jsonl` |
| Escalation | `escalation/` | code, triggers in `config/escalation.yaml` | `escalation.json` |
| Scheduler | `scheduler/` | code (idempotency keys in SQLite) | `scheduler.json` |
| Memory | `memory/` | code (LangGraph store) | notes per borrower |
| Tracing and cost | `tracing/`, `llm/client.py` | code, Langfuse when keys are set | `cost.jsonl` |

Frameworks: LangGraph (graph and store), Groq SDK, Pydantic, Langfuse. Python 3.11+.

## Docs
- `CREDIT_POLICY.md`: how the desk decides (one page, for the head of credit).
- `DESIGN.md`: the parts, what each sees and what it may not do alone.
- `RESULTS.md`: the general agent's quarter beside ours, changes and before/after runs.
- `docs/ARCHITECTURE.md`, `docs/DECISIONS.md`, `docs/PLAN.md`, `docs/EXTRAS.md`, `docs/HANDOFF.md`.

## Credit for what was reused
- The relay transport and MCP client follow my own Week 3 agent (`tamiopia/trp2-operator-agent`).
- `scripts/atif_summary.py` is the Sim Hours agent-builder guide's script, unchanged.
- Built with help from Claude (Anthropic); every decision the desk makes is mine to answer for.
