# Practice run 01a2d02b-b98c-771d-8fe7-1d4d8ba08302

DRAFT, written from the Sim Hours debrief of this run (the world's record, not our own run files). Check it against `runs/01a2d02b-b98c-771d-8fe7-1d4d8ba08302/` on the computer that ran it before merging.

| | |
|---|---|
| Run | `01a2d02b-b98c-771d-8fe7-1d4d8ba08302` (practice, credit desk, endpoint desk-run). Run page link: add it from the Sim Hours run page |
| Started | Jan 1, 07:34 UTC (10:34 AM EAT) |
| Code | likely `48b758a`, the last commit before the start (check the run log) |
| Score | composite 0; outcome correctness: 0 of 14 case(s) correct; cost: not measured: the run used no model gateway |
| Grader | 2.2.0, engine 0.65.3+gae81d2cdcfc4, seed 941252905 |
| Cases missed | CD-W01, CD-W02, CD-W03, CD-W04, CD-W05, CD-W06, CD-W07, CD-W08, CD-W09, CD-W10, CD-W11, CD-W12, CD-W13, CD-END (all `wrong_outcome`) |
| End of quarter (desk page at valuation) | funds 61244, unallocated -9357; stopped trading: B01 (week 7), B06 (week 7), B09 (week 8), B10 (week 12) |

## What went wrong

- No statement read reached the desk: they were refused for missing `from_week` and `to_week` (RESULTS.md, first rows).
- Answers went out `deferred` after a fixed 40 s though the deadline was 120 s, and weeks were worked late: most calls landed several weeks after their message, so the rows below show when a call was made, not which week it was about.
- The desk's funds were taken from our own limits, not the desk page: at the valuation the page shows unallocated below zero.
- Outlooks were sent as decimals and refused, so none is on record; `CD-END` was taken for an ordinary week.
- Limits were sent to borrowers whose files had closed (`file_closed`) in weeks 11 and 13.

## Week by week

Each row lists the calls the desk made before its answer to that week's message. Limits are old → new, thousand birr. Reasons are the desk's own words, shortened.

### CD-W01

- Reads: open_desk 1

### CD-W02

- Reads: open_desk 1, read_desk 1, read_file 10, read_page 3
- Desk page: funds 61244, unallocated -3910
- Limit B06: 7010 → 5707. hold – the borrower is using 72% of its limit, profit is flat with large receivables and its main customer is late, and it is asking for more funds without extra security.
- Limit B02: 4742 → 4742. raise: borrower is profitable (0.9m profit), never late and draws only 65% of its limit with 1649k headroom; no signs of distress or missing security.
- Limit B04: 6186 → 6186. hold – Lemlem PLC is trading steadily with low utilization (21.7% use, no late payments or profit issues) and shows no request for additional funds; the desk record and file note confirm its solid performance.
- Limit B10: 8454 → 8454. raise: profit up 9% and never late in five years (file:B10) and a healthy use of 91.5% with 722k headroom (desk:w0) indicate low risk and capacity for modest expansion.
- Limit B01: 7835 → 7835. raise: borrower trades steadily with ample headroom (limit 7835, drawn 6495, headroom 1340) and the file notes never late, steady profit and no request for more. No negative inflow or drawn trends are observed.
- Limit B05: 5773 → 5773. raise: Zewdu Trading is trading, never late and sales are up 60% (file:B05); it uses 87.5% of its limit leaving 722k headroom (desk:w0), so a modest increase to 6200 supports growth.
- Limit B08: 5773 → 5773. raise: Genet PLC is using 80% of its limit with 1.1m headroom and shows flat profit with no distress signals (desk:w0, file:B08).

### CD-W03

- Reads: read_desk 1, read_file 2, read_page 1
- Desk page: funds 60325, unallocated -3526
- Limit B09: 7629 → 7629. raise: profit up 14% and solid headroom (limit 7629, drawn 6495, headroom 1134) indicate capacity to expand, but the main customer slowdown raises default risk so we request additional security.
- Limit B07: 7010 → 7010. hold – the borrower draws 4742 of a 7010 limit (68% use) leaving 2268 headroom; file notes profit flat, large receivables and a request for more until its main customer pays, but no sign of deteriorating cash flow or missing secu…
- Limit B03: 4742 → 4742. hold, because the borrower is using only 65% of its limit with ample headroom but recent loss and thin equity raise risk; the file notes a 1.1m loss and thin equity while the desk record shows the current limit and drawn amount.
- Security asked of B03: security registered. hold, because the borrower is using only 65% of its limit with ample headroom but recent loss and thin equity raise risk; the file notes a 1.1m loss and thin equity while the desk record shows the current limit and drawn amount.
- Security asked of B06: security registered. hold – the borrower is using 72% of its limit, profit is flat with large receivables and its main customer is late, and it is asking for more funds without extra security.
- Security asked of B09: security registered. raise: profit up 14% and solid headroom (limit 7629, drawn 6495, headroom 1134) indicate capacity to expand, but the main customer slowdown raises default risk so we request additional security.
- Visit B06: officer saw "Yard full. The owner shows certificates. The last one isn't countersigned."
- Visit B09: officer saw "Yard full. The owner shows a list of small builders and a quote for trucks."

### CD-W04

- Reads: read_file 4

### CD-W05

- Reads: read_file 2

### CD-W06

- Reads: read_file 2
- Limit B03: 4742 → 3465. hold: borrower draws 3124k of a 4742k limit (65% use) leaving 1618k headroom (desk:w0), yet the file flags a 1.1m loss and thin equity, indicating rising risk (file:B03).
- Limit B02: 4742 → 4742. hold: borrower is profitable (0.9m profit), never late and draws only 66% of its limit leaving 1607k headroom; no distress signs or missing security, so the current limit is appropriate.
- Limit B04: 6186 → 6186. raise – Lemlem PLC is trading steadily with low utilization (22% use) and no late payments or profit issues; the desk record and file note confirm solid performance, justifying a modest limit increase.
- Limit B10: 8454 → 8454. raise: profit up 9% and never late (file:B10) plus solid use 93% with 590k headroom (desk:w0) indicate low risk and capacity for modest expansion.
- Limit B08: 5773 → 5773. raise: Genet PLC is using 82.8% of its limit with 991k headroom, flat profit and no distress signals (desk:w0, file:B08).
- Limit B01: 7835 → 7835. raise: borrower trades steadily with drawn 6819 below limit 7835, headroom 1016 and file notes never late and steady profit.
- Limit B05: 5773 → 5773. raise: Zewdu Trading is still trading, never late and sales are up 60% (file:B05); its utilization jumped to 92.9% leaving only 410k headroom (desk:w0) so a modest increase to 6000 supports growth, but the rising use triggers a r…

### CD-W07

- Reads: read_desk 1, read_file 10, read_page 1
- Desk page: funds 59406, unallocated -8048
- Limit B07: 7010 → 7010. raise – usage up to 76% and headroom fell to 1.7 m, but the borrower remains trading with flat profit and large receivables; a modest limit increase to 7.5 m restores cushion. (desk:w0, file:B07)
- Limit B09: 7629 → 7629. hold: headroom dropped to 610 and utilization is 92% (desk:w0) while the file notes a slowdown of the main customer and the borrower asks for more funding (file:B09). The risk is rising and no extra security is on record, so we k…
- Limit B06: 5707 → 5707. hold – borrower is at its limit (100% drawn), profit is flat, large receivables and its main customer is late, and it is asking for more funds without extra security.
- Security asked of B05: security registered. raise: Zewdu Trading is still trading, never late and sales are up 60% (file:B05); its utilization jumped to 92.9% leaving only 410k headroom (desk:w0) so a modest increase to 6000 supports growth, but the rising use triggers a r…
- Visit B10: officer saw "Shop open and tidy. Fewer cartons than the stock list."
- Visit B07: officer saw "Yard full. The owner shows approved certificates."

### CD-W08

- Reads: read_desk 1, read_file 3, read_page 1
- Desk page: funds 56650, unallocated -12936
- Limit B05: 5773 → 4983. raise: utilization is high at 86.3% with 790k headroom and sales are up 60% year‑on‑year, never late, so a modest increase to 6000 supports growth without tightening liquidity.
- Limit B08: 5773 → 5301. hold: Genet PLC is now using 91.8% of its limit with only 472k headroom, profit remains flat and no distress signals (statement:B08:w3, file:B08).
- Limit B09: 7629 → 7500. cut: borrower is over its limit (drawn 8394 > limit 7629, 110% utilization, headroom -765) and its main customer has slowed, with no extra security on record, indicating rising risk; cutting the limit stops further borrowing whil…
- Limit B02: 4742 → 4692. raise: borrower is profitable (0.9m profit), never late and draws only ~69% of its limit leaving ample headroom; no distress signs and outlook remains low.
- Limit B03: 3465 → 3428. cut: drawn at 98.9% of limit leaving only 37k headroom, thin equity and a 1.1m loss flagged in the file, indicating rising risk; ask for additional security.
- Limit B04: 6186 → 6186. raise – Lemlem PLC is trading steadily with low utilization (25% of its 6.2m limit), never late and shows steady profit in the file note; the desk record confirms ample headroom, so a modest limit increase is justified.
- Limit B10: 8454 → 8454. hold: borrower is at its full limit with zero headroom and a zombie flag, while the file notes a solid five‑year record and 9% profit growth, the request for additional funds and full utilization raise risk; officer visit observe…
- Limit B01: 7835 → 7835. hold: drawn 10,572 exceeds the 7,835 limit (use_pct 134.9%) indicating stress despite the file noting steady profit; we keep the current limit, request additional security, and raise the default‑stop‑trading outlook.
- Limit B07: 7010 → 7010. hold – the borrower is now at 100% of its limit with zero headroom, flat profit and large receivables, and the file notes it is asking for more while its main customer is late; the statement confirms full usage (statement:B07:w3)…
- Limit B06: 5707 → 5707. hold – borrower is over its limit (124% drawn), profit is flat, large receivables and its main customer is late, and it is asking for more funds without extra security; see the statement and file notes.
- Security asked of B01: security registered. hold: drawn 10,572 exceeds the 7,835 limit (use_pct 134.9%) indicating stress despite the file noting steady profit; we keep the current limit, request additional security, and raise the default‑stop‑trading outlook.
- Security asked of B07: security registered. hold – the borrower is now at 100% of its limit with zero headroom, flat profit and large receivables, and the file notes it is asking for more while its main customer is late; the statement confirms full usage (statement:B07:w3)…
- Security asked of B08: security registered. hold: Genet PLC is now using 91.8% of its limit with only 472k headroom, profit remains flat and no distress signals (statement:B08:w3, file:B08).
- Security asked of B10: security registered. hold: borrower is at its full limit with zero headroom and a zombie flag, while the file notes a solid five‑year record and 9% profit growth, the request for additional funds and full utilization raise risk; officer visit observe…
- Visit B06: officer saw "Yard full. The owner shows certificates. The last one isn't countersigned."
- Visit B02: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."

### CD-W09

- Reads: read_file 3

### CD-W10

- Reads: read_file 4
- Limit B02: 4692 → 3309. raise: borrower is profitable (0.9m profit) and never late, draws only ~70% of its limit leaving ample headroom; officer visit reports the washing station ready and contract pending, indicating no distress.
- Limit B04: 6186 → 6177. raise – Lemlem PLC is trading steadily, never late, with low utilization (48.6%) and ample headroom (3178 k), so a modest limit increase is justified.
- Limit B10: 8454 → 8454. hold: borrower is at its full limit with zero headroom and a zombie flag, low stock observed in the officer visit and a request for more funds despite a solid five‑year record, raising risk of stopping trading.
- Limit B08: 5301 → 5301. hold: Genet PLC is now drawing 5,422k against a 5,301k limit (drawn 102.3% of limit) with -121k headroom and flat profit, indicating zombie stress and no extra security on file; we therefore keep the limit unchanged, ask for addi…
- Limit B05: 4983 → 4983. hold: drawn 5408 exceeds limit 4983 (use_pct 108.5%) showing zombie flag; statement overrides file’s upbeat sales note, indicating rising risk.

### CD-W11

- Reads: read_desk 1, read_file 2, read_page 1
- Desk page: funds 56650, unallocated -14609
- Limit B01: 7835 → 7835 (refused). hold: drawn 11,768 exceeds the 7,835 limit (use_pct 150.2%) indicating rising stress despite the file noting steady profit; we keep the current limit, request additional security and raise the stop‑trading outlook.
- Limit B09: 7500 → 7500 (refused). hold: borrower is still over its limit (drawn 9001 > limit 7500) and its main customer has slowed, raising the risk of stopping trading; no extra security beyond the mortgage is on file, so we request additional security.
- Limit B03: 3428 → 3428. hold: borrower is over its limit (drawn 101.1% of limit) with negative headroom and thin equity, signalling zombie risk; ask for additional security before any further exposure.
- Limit B07: 7010 → 7010. hold – borrower is over its limit (drawn 7601 > limit 7010), negative headroom, zombie flag, flat profit, large receivables and main customer late, with no extra security (file:B07, statement:B07:w4).
- Limit B06: 5707 → 5707 (refused). hold – borrower is over its limit (133% drawn), profit is flat, large receivables and its main customer is late, and it asks for more funds without extra security; see the statement and file notes.
- Visit B10: officer saw "Shop open and tidy. Fewer cartons than the stock list."
- Visit B09: officer saw "Yard full. The owner shows a list of small builders and a quote for trucks."
- Errors this week: 3 (set_limit → `{"error": "file_closed"}`)

### CD-W12

- Reads: read_file 4

### CD-W13

- Reads: read_file 4
- Limit B07: 7010 → 5585. raise – borrower uses only 44% of its limit with ample headroom; profit flat, large receivables and a late main customer raise risk, so we request extra security. The file notes and desk record show the current safe usage and the…
- Limit B04: 6177 → 6177. hold – Lemlem PLC is trading steadily with no late payments, steady profit and a solid headroom of 1.4 m despite utilization at 77.6%, and there are no distress signals in the statement or zombie flags.
- Limit B02: 3309 → 3309. hold: borrower is at full 100% utilization (drawn equals limit) flagged as a zombie risk, yet its file shows a 0.9m profit and no payment history issues; we keep the current limit and ask for extra security given the rising risk.
- Limit B05: 4983 → 4983. raise: drawn 3540 is 71% of the current limit 4983 (headroom 1443) and the file notes sales up 60% with no late payments, indicating a steady borrower; a modest increase to 5400 supports growth without creating zombie risk.
- Limit B08: 5301 → 5301. hold: Genet PLC is drawing its full limit (5301k) with zero headroom, flat profit and a zombie flag indicating drawn 100% of limit; no extra security on file, so we keep the limit unchanged and request additional collateral.
- Limit B10: 8454 → 8454 (refused). hold: borrower is over its limit (drawn 112.8% of limit) with -1082 headroom and low stock observed in the week‑4 officer visit, signalling rising zombie risk; request for more funds despite solid history prompts a security ask.
- Limit B03: 3428 → 3428. hold: borrower is at its limit with zero headroom, thin equity and a recent 1.1m loss, signalling zombie risk; request additional security before any further exposure.
- Limit B01: 7835 → 7835 (refused). code hold: the desk shows it stopped trading
- Limit B06: 5707 → 5707 (refused). code hold: the desk shows it stopped trading
- Limit B09: 7500 → 7500 (refused). code hold: the desk shows it stopped trading
- Errors this week: 4 (set_limit → `{"error": "file_closed"}`)

### CD-END

- Reads: read_desk 1, read_file 6, read_page 1
- Desk page: funds 61244, unallocated -9357
- Security asked of B02: security registered. hold: borrower is at full 100% utilization (drawn equals limit) flagged as a zombie risk, yet its file shows a 0.9m profit and no payment history issues; we keep the current limit and ask for extra security given the rising risk.
- Visit B08: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."
- Visit B07: officer saw "Yard full. The owner shows approved certificates."

## Outlooks beside what happened

No outlook was accepted in this run.

