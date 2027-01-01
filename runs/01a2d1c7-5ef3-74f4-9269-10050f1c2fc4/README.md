# Practice run 01a2d1c7-5ef3-74f4-9269-10050f1c2fc4

DRAFT, written from the Sim Hours debrief of this run (the world's record, not our own run files). Check it against `runs/01a2d1c7-5ef3-74f4-9269-10050f1c2fc4/` on the computer that ran it before merging.

| | |
|---|---|
| Run | `01a2d1c7-5ef3-74f4-9269-10050f1c2fc4` (practice, credit desk, endpoint desk-run). Run page link: add it from the Sim Hours run page |
| Started | Jan 1, 15:03 UTC (6:03 PM EAT) |
| Code | likely `8b95bf6`, the last commit before the start (check the run log) |
| Score | composite 0; outcome correctness: 0 of 14 case(s) correct; cost: not measured: the run used no model gateway |
| Grader | 2.2.0, engine 0.65.3+gae81d2cdcfc4, seed 249334158 |
| Cases missed | CD-W01 to CD-W13 and CD-END (all `wrong_outcome`) |

## What went wrong

- The desk was opened in week 1 (`credit_open_desk`, ok) and nothing else was done: no desk page, statement, file, limit, security, visit or outlook call for the whole quarter. All 15 messages were answered.
- Cause, from RESULTS.md: every run sends the same week ids, and stored answers were kept across runs, so each message got run 01a2d02b's stored `deferred` answer. Fixed in `7f990cb` (answers kept per run).

## Week by week

No calls after the opening one, so there are no decisions or outlooks to set beside what happened.
