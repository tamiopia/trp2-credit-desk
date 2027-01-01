# Architecture

The short version for the head of credit is `DESIGN.md`. This page lists each part with its
input, its output and its file in the run folder.

```
START -> intake -> facts -> reconciler -> chains -> zombie -> judge -> allocator
      -> guard -> escalation -> scheduler -> memory -> END
```

Every part is `node(state, ctx) -> dict` in `src/credit_desk/<part>/node.py`. A repeat tick is
marked by intake and every later part does nothing.

| Part | In | Out | Run file |
|------|----|-----|----------|
| intake | tick | ledger, skip | steps.jsonl |
| facts (reader, notes reader) | the run's records | desk, records, pages, facts, signals, notes | week-NN/raw/, facts.json |
| reconciler | facts | settled disagreements (record trusted, reason) | reconciler.json |
| chains | files | trade and payer links, owner groups | chains.json |
| zombie | signals, officer readings | flags with the numbers | zombie.json |
| judge | one borrower's slice | limit, whether the loan can be repaid, outlook, visit value, reasons with record ids | judge.json, cost.jsonl |
| allocator | judgments, funds | limits that fit the funds | allocator.json |
| guard | allocations, policy.yaml | corrected or passed limits with rule ids | guard.json, guard.jsonl |
| escalation | verdicts | moves held for a person | escalation.json |
| scheduler | verdicts, held moves | the week's tool calls, each once | scheduler.json |
| memory | the week | one note per borrower; tick and week marked done | (store) |

Services through `DeskContext`: `llm/client.py` (every model call, cost per call), `tools/`
(the run's tools, arguments from tools/list), the store (SQLite in a real run), `tracing/`
(Langfuse spans, run files).

## Optional add-ons (off by default)
- Override log (`escalation/override_log.py`, `features.override_log`).
- Borrower explanation (`judge/explain.py`, `features.borrower_explanation`).
- Trace reviewer (`reviewer/review.py`, `features.trace_reviewer`): run by hand after a run, not a graph node.
