# Build plan: the Credit Desk (Dec 31, target 11 PM Addis)

The desk plays Debre Selam Bank's credit desk for one quarter (13 weekly ticks plus the valuation
tick) through the operator contract, operator@1.0.0. Code owns money, limits and records; the
model judges one borrower at a time. Every part writes what it decided to `runs/<run_id>/`.

## Steps, and what "done" means for each

| # | Step | Done when |
|---|------|-----------|
| 1 | **Front door + tick ledger** (`intake/`): relay worker (the Week 3 transport that passed Check contract), describe, start_session, deliver, status, stop; ticks kept in SQLite | a tick delivered twice is worked once, also after a restart (test) |
| 2 | **Desk tools** (`tools/`): one MCP client for the run's `credit_*` tools, argument names read from the run's tools/list schema; a local fake desk for tests and the bench | every tool call goes through one place and is logged; fake desk plays a full quarter |
| 3 | **Reader + fact builder** (`facts/`): reads desk, files, statements, pages each week; finds borrowers, limits, drawn amounts and weekly inflows by the data's shape, not by guessed names; officer notes through the small notes reader | raw records saved per week; facts carry record ids (test on two data shapes) |
| 4 | **Reconciler**: records that disagree (file vs statement vs officer) settled with the record trusted and why | each settled figure names its record and reason (test) |
| 5 | **Chains + groups**: who pays whom, shared payers, shared owners (group) | neighbours of a borrower found; a group counted together for the cap (test) |
| 6 | **Zombie detector**: inflows falling while drawn rises, drawn near the limit, new money paying old debt | flags carry the weeks and numbers behind them (test) |
| 7 | **Judge** (main model): one borrower's slice only, strict JSON: proposed limit, security yes/no, outlook %, reasons citing record ids; safe hold when the model fails | an answer citing no record id is dropped; no model means hold, never increase (test) |
| 8 | **Allocator**: fits proposals to funds by expected value per birr | funds in use (limit or drawn, higher) never above funds (test) |
| 9 | **Guard**: funds, central bank cap per borrower and group, size of one move, harsh-step rule, all from `config/policy.yaml` | a move over the cap is corrected and logged in guard.jsonl (test) |
| 10 | **Escalation**: large or unclear moves held at the safe value, case written down | held moves never sent (test) |
| 11 | **Scheduler**: sets limits, asks security, plans 2 officer visits a week, files outlooks at weeks 2, 6, 10; idempotency keys in SQLite | the same move is never sent twice, even after a restart (test) |
| 12 | **Memory**: one short note per borrower per week, not the whole history | notes recalled next week (test) |
| 13 | **Trace + cost**: steps.jsonl, guard.jsonl, cost.jsonl per run; Langfuse when keys are set | every model call has tokens and USD in cost.jsonl |
| 14 | **Replay bench**: whole quarters on the fake desk with seeds; book value proxy and Brier score | before/after numbers for a change come from one command |
| 15 | **Hand-off** (`CLAUDE.md`, `docs/HANDOFF.md`): how Claude Code runs practice, reads debriefs, improves one change at a time | written and pushed |
| 16 | **Control-room view** (only if time): read-only page over runs/ | reads files only, can't touch the graded path |

Order of work: 1, 2, 3, 7, 9, 11 first (a desk that can play a quarter safely), then 4, 5, 6, 8,
10, 12, 13, 14, then 15, then 16. Each part is committed with its tests; a fresh install and the
whole test suite pass before each push.

## Lessons applied (from Weeks 2, 3 and the Week 4 interim)

| Lesson | Where it is now |
|--------|-----------------|
| Week 2: runs were lost because deliver answered too slowly | deliver answers at once and the week is worked on a worker thread (`intake/frontdoor.py`) |
| Week 3 Control and truth 3/5: no trace that guards worked | `guard.jsonl` per run, one line per corrected or stopped move; tests that a check stops a move |
| Week 3 Cost and claims 3/5, tenx cost 0/5 "no model gateway" | every model call goes through `llm/client.py`; tokens and USD per call in `cost.jsonl` and Langfuse |
| Week 3 Architecture 3/5: parts not tied to runs | each part writes its own output per week to `runs/<run_id>/week-NN/` |
| Week 3 Validation 3/5: evidence cut short | runs and bench output kept whole, nothing truncated in run files |
| Market Week MW-17: action after a rejected approval; ids must be exact | held (escalated) moves are never sent; borrower ids used exactly as the desk gives them |
| MW-18: a retry created a duplicate | every write has an idempotency key kept in SQLite; checked before any send |
| MW-09: asked for more than allowed | caps and move sizes enforced in code by the guard, from `config/policy.yaml`, never in a prompt |
| Week 3: double send after a restart | tick ledger and outbox on disk; a repeat tick returns the first answer and does nothing |
| Week 2/3 harness: data names were guessed (an item list under an unexpected name) | tool arguments read from the run's tools/list; borrowers and numbers found by shape; raw records saved for each week |
| His rule: the harness stays general | no borrower names, world facts or answer keys in code or prompts |
| 0.8.1: answer first helped | reasons are short and lead with the decision |
| Interim: copies of one fact disagree | the reconciler settles each figure from a named record with a reason |
| Interim: a tick can arrive twice | tick ledger: second delivery is a no-op |
| Interim: a total looks fine while the parts are wrong | the guard checks each borrower, each group and the total |

## Optional add-ons (off by default, do not change the graded path)
- Override log (`features.override_log`): officer overrides saved and replayed.
- Borrower explanation (`features.borrower_explanation`): one plain sentence per decision.
