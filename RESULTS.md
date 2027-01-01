# Results

(Fill from real runs. Each figure needs a file in runs/ behind it.)

## The general agent's quarter beside ours
The brief's general agent scored 28 on its quarter. Our run: `runs/<run_id>/` (score: ...).
Decisions that separate them: ...

## The two decisions that cost our desk the most
1. ...
2. ...

## Changes, with the runs before and after
| Change | Why (which run and decision) | Runs before | Runs after | Holds for one quarter or carries over |
|--------|------------------------------|-------------|------------|----------------------------------------|
| Files and console output use UTF-8 explicitly | On Windows the default is cp1252: `control_room.py` crashed on `→`, so 1 of 44 tests failed | No Sim Hours run yet. Bench, no model, seeds 1 2 3: mean 2,792.8 | Same bench: mean 2,792.8 (`runs/bench-utf8.json`) | Carries over: it changes no decision, only how files are read and printed |
| Relay connection: reply first and ack after, connections kept open, describe built once at start, times logged | Check health timed out at 5 s: each call opened a new TLS connection | Check health: `endpoint_timeout`, 5,002 ms. Bench, no model, seeds 1 2 3: mean 2,792.8 | Check health: ok, 353 ms. Same bench: mean 2,792.8 | Carries over: it changes no decision, only how answers are sent |
| Statements are read with the weeks the tool asks for (the last 12 closed weeks); a refused call is not sent again; the fake desk refuses calls the run would refuse | Practice run 01a2d02b, every week: all statement reads failed on missing `from_week` and `to_week`, three tries each | 01a2d02b: 0. Bench, no model, seeds 1 2 3: mean 2,792.8 | No Sim Hours run yet. Same bench: mean 2,792.8 (`runs/bench-statement-weeks.json`) | Carries over: it is about reading the bank's records, not this quarter |
| Records are read five at once over kept-open connections; a limit that stays the same isn't sent, nor anything to a borrower that stopped; the desk opens once | Practice run 01a2d02b: a week took 3 to 8 minutes against the two the run gives; most limit calls changed nothing | 01a2d02b: 5 of 13 weeks finished, score 0. Bench, no model, seeds 1 2 3: mean 2,792.8 | No Sim Hours run yet. Same bench: mean 2,792.8 (`runs/bench-speed.json`) | Carries over: same decisions, fewer and faster calls |
| A deliver answer waits for the week until 15 s before the message's own deadline; a week still queued when a newer tick arrives is dropped | Practice run 01a2d02b: every answer was `deferred` after a fixed 40 s, though the deadline was 120 s; "week 3" was worked when the desk was in week 6 | 01a2d02b: 0 of 14 answers `handled`, score 0. Bench, no model, seeds 1 2 3: mean 2,792.8 | No Sim Hours run yet. Same bench: mean 2,792.8 (`runs/bench-deadline.json`) | Carries over: it is about when to answer, not what to decide |
| The run's answers are taken out of their envelope, so the desk page's week, funds, one-borrower limit and groups are found; a refused move counts as an error | Practice run 01a2d02b: funds taken as 65,154 (the sum of our own limits), not the 61,244 on the page; the funds and single-borrower checks never ran; limits for closed files were logged as sent | 01a2d02b: 0. Bench, no model, seeds 1 2 3: mean 2,792.8 | No Sim Hours run yet. Same bench: mean 2,792.8 (`runs/bench-desk-page.json`). The run's saved pages now give the right figures for all five weeks | Carries over: figures are found by shape, no borrower or amount is written in |
| Outlooks go out as whole percents when the tool asks for them | Practice run 01a2d02b, week 2: the one outlook filed was refused (sent 10.0, the tool takes integers) | 01a2d02b: 0. Bench, no model, seeds 1 2 3: mean 2,792.8 | No Sim Hours run yet. Same bench: mean 2,792.8 (`runs/bench-outlook.json`) | Carries over: the shape comes from the tool's own schema |
| The last message is recognised by its id as well as its kind; intake logs each message's kind | Practice run 01a2d02b: `CD-END` was taken for an ordinary week, so `valuation.json` was never written | 01a2d02b: 0. Bench, no model, seeds 1 2 3: mean 2,792.8 | No Sim Hours run yet. Same bench: mean 2,792.8 (`runs/bench-end-message.json`) | Carries over: any id ending in end, final or valuation with no week |
| Token counts are kept in `cost.jsonl` (only secrets are hidden) | After practice run 01a2d02b `run_summary.py` crashed: `tokens_in` was hidden as if it were a secret | 01a2d02b: no summary. Bench, no model, seeds 1 2 3: mean 2,792.8 | The same run's summary now prints. Same bench: mean 2,792.8 (`runs/bench-token-counts.json`) | Carries over: it changes no decision |
| Add-on, off by default: the trace reviewer lists a run's failures and drafts one fix; a person approves it and the bench checks it | After each run the traces were read by hand. Tried on copies of practice runs 01a2d02b and 01a2d1c7: the first drafts named wrong causes, so it now sees the fields a failed call sent beside those required, and drafts nothing when no error was traced | 01a2d1c7: 0 (not caused or fixed by this change). Tests before: 72, one timing test failed once under load, then passed 5 of 5 alone. Bench, no model, seeds 1 2 3: mean 2,792.8 | Tests: 84 pass. Same bench: mean 2,792.8 (`runs/bench-trace-reviewer.json`). On the copies: the cause of 01a2d02b is right, and 01a2d1c7 gets no guess | Carries over: it changes no decision and is off |

## Local bench (fake desk, not the real world)
`python -m replay.bench --seeds 1 2 3 --no-model --label code-only` on Dec 31: mean book value
2,793 against 879 below zero for a desk that keeps every limit (`runs/bench-code-only.json`).
