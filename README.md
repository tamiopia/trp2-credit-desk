# TRP2 Week 4: The Credit Desk

A modular LangGraph agent for the Week 4 credit desk. Every part of the design lives in its own
folder with one `node.py`, and the parts meet only in `src/credit_desk/graph.py`.

**Status: starter.** The wiring, types, memory, tracing, model client, tests and replay bench are
in place. The business rules (chains, zombie signals, the judge's decision list, the allocator's
amounts, the guard's rules, the notes reader's fields) are stubs marked `TODO`, to be written from
the Week 4 brief.

## Run it

```bash
python -m venv .venv && source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
cp .env.example .env                                    # add GROQ_API_KEY, Langfuse keys if you have them
pytest
credit-desk --graph                                     # print the graph (Mermaid)
credit-desk --no-model --ticks replay/cases/two-records-disagree.json
python -m replay.bench replay/cases/empty-tick.json
```

No test needs a network, a model key or a Langfuse account.

## Layout

```
credit-desk/
├── pyproject.toml
├── README.md
├── .env.example
├── config/
│   ├── settings.yaml        # model names, Langfuse keys by env var, tick length, add-on switches
│   ├── policy.yaml          # guard rules and limits
│   ├── escalation.yaml      # what goes to a person
│   └── prompts/
│       ├── judge.md
│       └── notes_reader.md
├── src/credit_desk/
│   ├── main.py              # entry point, runs the desk
│   ├── graph.py             # LangGraph wiring, the only place parts meet
│   ├── state.py             # shared typed state + the context every node gets
│   ├── settings.py          # loads config/
│   ├── schemas/             # typed inputs and outputs for every part
│   ├── llm/client.py        # the one model client
│   ├── intake/              # front door + tick ledger
│   ├── facts/               # fact builder + notes_reader.py
│   ├── reconciler/
│   ├── chains/              # chain engine
│   ├── zombie/              # zombie detector
│   ├── judge/               # + explain.py (add-on)
│   ├── allocator/
│   ├── guard/
│   ├── escalation/          # human hand-off + override_log.py (add-on)
│   ├── scheduler/
│   ├── memory/              # remember, recall, search, forget over the store
│   ├── tracing/             # Langfuse trace + cost
│   └── tools/               # Sim Hours tool calls
├── replay/                  # replay bench and saved cases
├── tests/                   # one test folder per part + test_graph.py
├── docs/
│   ├── ARCHITECTURE.md
│   └── DECISIONS.md
└── runs/                    # run logs, git ignored
```

## The parts, in order

| # | Part | Folder | What it does | Now |
|---|------|--------|--------------|-----|
| 1 | Front door + tick ledger | `intake/` | Takes the tick, writes every event to the ledger, marks duplicates (this tick or earlier ticks) | working |
| 2 | Fact builder | `facts/` | Records become facts tied to record ids; officer visit notes go to the small notes reader (fixed fields + record ids only) | working, field list TODO |
| 3 | Reconciler | `reconciler/` | Facts about the same subject and field that disagree become discrepancies | working |
| 4 | Chain engine | `chains/` | Multi-step processes per subject: which steps are ready, done or broken | stub |
| 5 | Zombie detector | `zombie/` | Subjects that look alive but have no real activity | stub |
| 6 | Judge | `judge/` | Main model decides per case; answers must cite record ids from the case | working, decision list TODO |
| 7 | Allocator | `allocator/` | Judgments become actions with amounts, in order | stub |
| 8 | Guard | `guard/` | Checks every action against `config/policy.yaml` | stub (no rules yet) |
| 9 | Escalation | `escalation/` | Anything the guard sends to a person waits as a pending escalation | working, triggers TODO |
| 10 | Scheduler | `scheduler/` | Allowed actions get an idempotency key; never sent twice, even after a restart | working |
| 11 | Memory | `memory/` | `remember`, `recall`, `search`, `forget` over the LangGraph store | working |
| - | Tracing | `tracing/` | One span per part, cost per model call, to Langfuse when keys are set | working |
| - | Tools | `tools/` | Sim Hours calls | stub |
| - | Replay bench | `replay/` | Reruns saved ticks so two versions can be compared | working |

## Optional add-ons (off by default)

Both sit behind switches in `config/settings.yaml` under `features:`. With both off (the default),
the core path is exactly the same: `tests/test_graph.py` checks that.

- **Override log** (`features.override_log`, `escalation/override_log.py`): when an officer
  overrides the desk, a small record is saved to memory (what the desk decided, what the human
  chose, one line why). `replay/bench.py compare_overrides()` reruns those ticks and shows whether
  the desk now matches the human.
- **Borrower explanation** (`features.borrower_explanation`, `judge/explain.py`): each judge
  decision carries one plain sentence a borrower could read, with no record ids.

## Config

- `config/settings.yaml`: model ids (`provider:model`), env var names for keys, tick length, add-on switches.
- `config/policy.yaml`: guard rules (empty until written from the brief).
- `config/escalation.yaml`: extra escalation triggers (empty until written).
- `config/prompts/`: judge and notes reader prompts.

Secrets live only in `.env` (git ignored).
