# Architecture

One LangGraph graph runs once per tick. Every part is one node with the same shape:

```python
def node(state: DeskState, ctx: DeskContext) -> dict   # returns only its own keys
```

`state.py` holds the shared typed state, `schemas/` holds the types each part reads and writes,
and `graph.py` is the only file that imports more than one part. A part never reaches inside
another part's folder.

```
START -> intake -> facts -> reconciler -> chains -> zombie -> judge -> allocator
      -> guard -> escalation -> scheduler -> memory -> END
```

Cross-cutting services come in through `DeskContext`: the model client (`llm/`), the store used by
`memory/`, the tracer (`tracing/`) and the Sim Hours tools (`tools/`).

## 1. Front door + tick ledger (`intake/`)
In: `tick: TickInput`, previous `ledger`. Out: `ledger`, `events` (new only).
Every event is written to the ledger. An event id already seen in this tick, or in memory from an
earlier tick, is marked `duplicate` and goes no further.

## 2. Fact builder (`facts/`)
In: `events`. Out: `facts`, `notes`, `costs`.
Structured records map to facts in code, each tied to its record ids. Officer visit notes are
subjective, so they go to the small notes reader (`notes_reader.py`), which may fill only the fixed
fields in `NOTE_FIELDS` and may cite only the record ids it was given; code drops anything else.

## 3. Reconciler (`reconciler/`)
In: `facts`. Out: `discrepancies`.
Facts about the same subject and field that disagree become one discrepancy with every record id.
It decides nothing.

## 4. Chain engine (`chains/`)
In: facts, memory. Out: `chain_steps`. Stub. Tracks multi-step processes per subject.

## 5. Zombie detector (`zombie/`)
In: facts, memory. Out: `zombies`. Stub. Flags subjects with no real activity.

## 6. Judge (`judge/`)
In: discrepancies, zombies, chain steps. Out: `judgments`, `costs`, `errors`.
One case per subject. The main model answers in a strict JSON schema. An answer that cites no
record id from its case is dropped and logged, so every decision can be traced to records.

## 7. Allocator (`allocator/`)
In: `judgments`. Out: `allocations`. Stub: one action per judgment, ordered by confidence.

## 8. Guard (`guard/`)
In: `allocations`, `config/policy.yaml`. Out: `verdicts` (allowed, needs_human, rule ids).
Stub until rules are written.

## 9. Escalation (`escalation/`)
In: `verdicts`, `config/escalation.yaml`. Out: `escalations`.
Right after the guard. A verdict that needs a person becomes a pending escalation and is not
scheduled.

## 10. Scheduler (`scheduler/`)
In: verdicts, escalations, allocations. Out: `scheduled`.
Each action gets an idempotency key (tick, subject, action, judgment). Keys are kept in memory, so
the same action is never scheduled twice, even after a restart.

## 11. Memory (`memory/`)
`remember`, `recall`, `search`, `forget` wrap the LangGraph store's put, get, search and delete.
Keys live under `(namespace, kind)`. The node at the end of each tick saves the ledger.

## Tracing (`tracing/`)
Each node runs inside a span; any `costs` a node returns are logged as generations with tokens
and USD. With no Langfuse keys, tracing is a no-op.

## Model client (`llm/client.py`)
The one place models are called. `provider:model` ids, strict JSON schema output, retries with
backoff, cost per call from a price table.

## Tools (`tools/`)
The only place the desk talks to Sim Hours. Stub, plus `FakeTools` for tests.

## Replay bench (`replay/`)
Reruns saved ticks (`replay/cases/*.json`) through the desk and prints what it judged, scheduled
and escalated, so two versions can be compared on the same input.

## Optional add-ons (off by default)
Both are switched in `config/settings.yaml` under `features:`. When off, they add no keys to the
state, no fields to the judge's schema and no store writes; `tests/test_graph.py` checks this.

- **Override log** (`escalation/override_log.py`): saves pending escalations; when a human answer
  event differs from the desk's action, saves an `OverrideRecord` (desk decision, human choice,
  one line why). `replay.bench.compare_overrides()` checks new runs against those choices.
- **Borrower explanation** (`judge/explain.py`): adds one field to the judge's schema and cleans
  it to one plain sentence with no record ids.
