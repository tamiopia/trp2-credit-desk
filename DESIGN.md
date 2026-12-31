# Design

One LangGraph graph runs once per weekly tick. Code owns money, limits, rules and records; the
model judges one borrower at a time. Parts meet only in `src/credit_desk/graph.py`.

```
tick -> intake -> facts -> reconciler -> chains -> zombie -> judge -> allocator -> guard -> escalation -> scheduler -> memory
```

## The agents and their tools

| Part | Tools it calls | What enters its context, from where, how big | What is kept out |
|------|----------------|----------------------------------------------|------------------|
| Front door + ledger | none (answers describe, start_session, deliver, status, stop) | the tick: id, kind, week | everything about borrowers |
| Reader / fact builder | credit_read_desk, credit_read_file, credit_read_statement, credit_read_page | all records, saved whole to `week-NN/raw/` | judgement |
| Notes reader (small model) | none | one officer visit's text (about 1 KB) and its record id | other records, other borrowers |
| Reconciler, chains, zombie | none | facts and signals in code | model calls |
| Judge (main model) | none | ONE borrower: desk row, signals, last 8 statement weeks, file (≤1.8 KB), settled disagreements, zombie flags, chain neighbours' limits and trends, last week's memory note, last visit, handbook (≤3 KB), closed files and market (≤1.2 KB each); about 8 to 12 KB | the funds total, other borrowers' raw records, earlier weeks' full history |
| Allocator | none | all proposals, outlooks, desk funds | model calls, raw records |
| Guard | none | allocations, desk funds and capital, groups, `config/policy.yaml` | model calls |
| Escalation | none | verdicts, judge confidence, `config/escalation.yaml` | model calls |
| Scheduler | credit_set_limit, credit_ask_security, credit_send_officer, credit_file_outlook | verdicts, held moves, visit values, outlooks | anything not decided this week |

Tool arguments are filled from the run's own tools/list schema; records are read by their shape
(a list of objects with borrower-like ids, a list of weekly rows), never by guessed field names.

## What the desk remembers from week to week
Kept in a SQLite store in the run's data folder (survives a restart), not the whole history:
- one note per borrower: the week, the limit sent, the decision, the outlook, one line why, up to 3 flags;
- the last officer visit per borrower; which borrowers have security registered;
- the tick ledger (ticks and weeks worked) and an idempotency key for every move sent;
- the handbook and closed files, read once per run.
Each week the judge gets last week's note and the last visit, and re-reads the records.

## What the agent may not do alone
Checked in code after the model, from `config/policy.yaml` (guard) and `config/escalation.yaml`:
- **Funds:** total funds in use (limit, or drawn where higher) never above the desk's funds (G-FUNDS; the allocator also keeps a 2% reserve).
- **Central bank cap:** one borrower, and a group of borrowers with the same owners counted together, at most 25% of capital (G-CAP, G-GROUP). If capital can't be read, 25% of desk funds.
- **Size of one move:** a raise at most 25% of the old limit in a week (G-MOVE).
- **Harsh steps:** a limit below drawn and more than 3% under the old limit is set to drawn unless the outlook is at least 70% (G-HARSH).
- **Held for a person:** a raise over 20%, a raise the judge is less than 0.5 sure of, or a raise without a model judgement is held at the current limit (escalation).
- **No model, no raise:** when the model is missing, fails or cites no record from the slice, code holds the limit and frees unused headroom of flagged borrowers.
- **Once only:** a tick arriving twice, or the same week under a new id, is worked once; every move carries an idempotency key.

Each correction is one line in `runs/<run_id>/guard.jsonl`; held moves are in `week-NN/escalation.json`.
