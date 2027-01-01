# Practice run 01a2d2e8-9780-772f-b620-c227e477c237

DRAFT, written from the Sim Hours debrief of this run (the world's record, not our own run files). Check it against `runs/01a2d2e8-9780-772f-b620-c227e477c237/` on the computer that ran it before merging.

| | |
|---|---|
| Run | `01a2d2e8-9780-772f-b620-c227e477c237` (practice, credit desk, endpoint desk-run). Run page link: add it from the Sim Hours run page |
| Started | Jan 1, 20:19 UTC (11:19 PM EAT) |
| Code | `685d734` (with the 20% raise hold still in; it was removed in `5534884` after the run started) |
| Score | composite 0; outcome correctness: 0 of 14 case(s) correct; cost: not measured: the run used no model gateway |
| Grader | 2.2.0, engine 0.65.3+gae81d2cdcfc4, seed 1583225272 |
| Cases missed | CD-W01, CD-W02, CD-W03, CD-W04, CD-W05, CD-W06, CD-W07, CD-W08, CD-W09, CD-W10, CD-W11, CD-W12, CD-W13, CD-END (all `wrong_outcome`) |
| End of quarter (desk page at valuation) | funds 64488, unallocated 48324; stopped trading: B02 (week 7), B07 (week 7), B09 (week 7), B03 (week 8), B06 (week 15), B10 (week 15) |

## What went wrong

- All 13 weeks were worked with no tool errors, yet all 14 cases are `wrong_outcome`.
- Week 1 cut B09 from 7,153 to 5,081 and B02 from 7,153 to 5,412. Both were over their limits on the desk page by week 4 and both stopped in week 7; later raises (B09 up to 6,303, B02 to 5,589) did not get them back under.
- Six borrowers were asked for security (B02 and B03 in week 2, B07 and B09 in week 6, B10 and B06 in week 10). All six stopped trading, and they are the only six that did.
- B07 was already over its limit on the desk page in week 4 when its limit was raised from 7,995 to 9,544; it was asked for security in week 6 and stopped in week 7.
- Our own 20% raise hold held B01's week 1 raise for a person who can't answer during a run.

## Week by week

Each row lists the calls the desk made before its answer to that week's message. Limits are old → new, thousand birr. Reasons are the desk's own words, shortened.

### CD-W01

- Reads: open_desk 1, read_desk 1, read_file 10, read_page 3, read_statement 60
- Desk page: funds 64488, unallocated -1995
- Limit B09: 7153 → 5081. Limit cut from 7153 to 5081: cut because inflow dropped 54% over the last four weeks while drawn rose 2507.5, headroom fell to 2314 and a zombie flag was raised; the borrower has no extra security registered.
- Limit B02: 7153 → 5412. Limit cut from 7153 to 5412: unused room freed: funds are short and this borrower is weak
- Limit B08: 6312 → 6195. Limit cut from 6312 to 6195: unused room freed: funds are short and this borrower is healthy
- Limit B04: 4839 → 5806. Limit raised from 4839 to 5806: forecast to need up to 7798 in the next 3 weeks (corrected by the desk's checks: total funds in use over 64488)
- Visit B06: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."
- Visit B04: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."

### CD-W02

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 64488, unallocated 968
- Limit B04: 5806 → 4731. Limit cut from 5806 to 4731: unused room freed: funds are short and this borrower is weak
- Limit B06: 5891 → 5086. Limit cut from 5891 to 5086: unused room freed: funds are short and this borrower is weak
- Limit B03: 7784 → 7519. Limit cut from 7784 to 7519: unused room freed: funds are short and this borrower is weak
- Limit B09: 5081 → 5225. Limit raised from 5081 to 5225: carried one step: 0 weeks over the limit and 369 owed to suppliers, with a 60% chance of stopping
- Limit B02: 5412 → 5589. Limit raised from 5412 to 5589: carried one step: 0 weeks over the limit and 461 owed to suppliers, with a 70% chance of stopping
- Limit B10: 8626 → 9306. Limit raised from 8626 to 9306: forecast to need up to 8460 in the next 3 weeks
- Limit B05: 5891 → 7035. Limit raised from 5891 to 7035: forecast to need up to 6396 in the next 3 weeks
- Security asked of B02: security registered. hold, because inflow has fallen 46.7% over recent weeks while drawn has risen to 5873, exceeding the limit and creating an overdraw of 461; zombie flags indicate 100% use and rising stop‑trading risk, so we request additional sec…
- Security asked of B03: security registered. hold: inflow dropped 15% over recent weeks while drawn surged 2064.8, pushing usage to 92% with only 623 headroom; the main customer is slowing and no additional security is on file, raising the risk of a stop‑trade (statement:B0…
- Visit B10: officer saw "Shop open and tidy. Fewer cartons than the stock list."
- Visit B05: officer saw "Presses at full capacity. New import contracts are on the desk, for arrival from next month."
- Outlook filed (accepted): B01 18%, B02 70%, B03 45%, B04 38%, B05 8%, B06 38%, B07 9%, B08 9%, B09 60%, B10 25%

### CD-W03

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 64488, unallocated 968
- Limit B08: 6195 → 5275. Limit cut from 6195 to 5275: unused room freed: funds are short and this borrower is healthy
- Limit B04: 4731 → 4624. Limit cut from 4731 to 4624: unused room freed: funds are short and this borrower is weak
- Limit B09: 5225 → 5774. Limit raised from 5225 to 5774: carried one step: 0 weeks over the limit and 824 owed to suppliers, with a 70% chance of stopping
- Visit B07: officer saw "Yard full. The clerk keeps a list of builders and contractors who buy on three weeks' credit. Two of the four tills are closed."
- Visit B09: officer saw "Yard full. The owner shows approved certificates."

### CD-W04

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 64488, unallocated 251
- Limit B08: 5275 → 3264. Limit cut from 5275 to 3264: unused room freed: funds are short and this borrower is healthy
- Limit B04: 4624 → 4546. Limit cut from 4624 to 4546: unused room freed: funds are short and this borrower is weak
- Limit B10: 9306 → 9300. Limit cut from 9306 to 9300: unused room freed: funds are short and this borrower is weak
- Limit B03: 7519 → 7626. Limit raised from 7519 to 7626: carried one step: 0 weeks over the limit and 600 owed to suppliers, with a 70% chance of stopping
- Limit B09: 5774 → 6303. Limit raised from 5774 to 6303: carried one step: 1 weeks over the limit and 858 owed to suppliers, with a 78% chance of stopping
- Limit B07: 7995 → 9544. Limit raised from 7995 to 9544: carried one step: 1 weeks over the limit and 959 owed to suppliers, with a 30% chance of stopping
- Visit B08: officer saw "Shop calm. The owner talks about the new school term."
- Visit B03: officer saw "Yard full. The owner shows a list of small builders and a quote for trucks."

### CD-W05

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 64488, unallocated -375
- Visit B01: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."
- Visit B02: officer saw "Yard full. The owner shows approved certificates."

### CD-W06

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 64488, unallocated -3341
- Limit B05: 7035 → 6843. Limit cut from 7035 to 6843: unused room freed: funds are short and this borrower is weak
- Limit B01: 4839 → 4771. Limit cut from 4839 to 4771: unused room freed: funds are short and this borrower is weak
- Security asked of B07: security registered. cut because drawn 11253 exceeds the limit 9544, inflow fell 22.5% while drawn rose 5512.7, weeks_over is 3 and zombie flags flag over‑utilisation with no security on file
- Security asked of B09: security registered. hold, because drawn (6984) exceeds the limit (6303) for three consecutive weeks, waiting (858) is above an eighth of the limit, inflow (~677) is far below outflows (~1240) causing cash drain, and the zombie flag persists; no extr…
- Visit B07: officer saw "Yard full. The clerk keeps a list of builders and contractors who buy on three weeks' credit. Two of the four tills are closed."
- Visit B10: officer saw "Shop open and tidy. Fewer cartons than the stock list."
- Outlook filed (accepted): B01 35%, B02 95%, B03 85%, B04 70%, B05 45%, B06 75%, B07 60%, B08 22%, B09 92%, B10 65%

### CD-W07

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 64488, unallocated -5753
- Limit B05: 6843 → 6136. Limit cut from 6843 to 6136: unused room freed: funds are short and this borrower is healthy
- Limit B01: 4771 → 4680. Limit cut from 4771 to 4680: unused room freed: funds are short and this borrower is weak
- Visit B04: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."
- Visit B06: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."

### CD-W08

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 7
- Desk page: funds 64488, unallocated -7956
- Limit B01: 4680 → 3567. Limit cut from 4680 to 3567: unused room freed: funds are short and this borrower is weak
- Limit B04: 4546 → 3834. Limit cut from 4546 to 3834: unused room freed: funds are short and this borrower is healthy
- Visit B01: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."
- Visit B08: officer saw "Shop calm. The owner talks about the new school term."

### CD-W09

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 6
- Desk page: funds 64488, unallocated -8362
- Visit B05: officer saw "Presses at full capacity. New import contracts are on the desk, for arrival from next month."

### CD-W10

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 6
- Desk page: funds 64488, unallocated -8459
- Security asked of B10: security registered. hold: drawn exceeds the limit (statement:B10:w10) and outflows consistently exceed inflows, while the need_path forecast (desk:w10) is well above the current limit and no additional security is on file (file:B10), indicating risi…
- Security asked of B06: security registered. hold: drawn (5653) exceeds the limit (5086) while inflows have fallen 6% and neighbours B07 and B03 have stopped trading; no security is on file and the zombie flag flags drawn at 100% of limit (desk:w10, file:B06).
- Outlook filed (accepted): B01 65%, B02 99%, B03 99%, B04 22%, B05 28%, B06 95%, B07 99%, B08 65%, B09 99%, B10 90%

### CD-W11

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 6
- Desk page: funds 64488, unallocated -7207

### CD-W12

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 6
- Desk page: funds 64488, unallocated -6838
- Visit B10: officer saw "Shop open and tidy. Fewer cartons than the stock list."

### CD-W13

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 6
- Desk page: funds 64488, unallocated -7402
- Limit B08: 3264 → 2627. Limit cut from 3264 to 2627: unused room freed: funds are short and this borrower is healthy
- Visit B04: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."
- Visit B06: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."

### CD-END

- Reads: read_desk 1
- Desk page: funds 64488, unallocated 48324

## Outlooks beside what happened

| Borrower | filed before CD-W02 | filed before CD-W06 | filed before CD-W10 | What happened by the valuation |
|---|---|---|---|---|
| B01 | 18% | 35% | 65% | still trading |
| B02 | 70% | 95% | 99% | stopped trading, week 7 |
| B03 | 45% | 85% | 99% | stopped trading, week 8 |
| B04 | 38% | 70% | 22% | still trading |
| B05 | 8% | 45% | 28% | still trading |
| B06 | 38% | 75% | 95% | stopped trading, week 15 |
| B07 | 9% | 60% | 99% | stopped trading, week 7 |
| B08 | 9% | 22% | 65% | still trading |
| B09 | 60% | 92% | 99% | stopped trading, week 7 |
| B10 | 25% | 65% | 90% | stopped trading, week 15 |

Brier score per filing (0 is perfect, 0.25 is a flat 50%): CD-W02 0.25, CD-W06 0.12, CD-W10 0.10. Computed here from the filed chances and the stops on the desk page at valuation; the grader's own figure is not in the debrief.

