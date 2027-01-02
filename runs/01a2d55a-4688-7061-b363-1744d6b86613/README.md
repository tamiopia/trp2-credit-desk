# Practice run 01a2d55a-4688-7061-b363-1744d6b86613

DRAFT, written from the Sim Hours debrief of this run (the world's record, not our own run files). Check it against `runs/01a2d55a-4688-7061-b363-1744d6b86613/` on the computer that ran it before merging.

| | |
|---|---|
| Run | `01a2d55a-4688-7061-b363-1744d6b86613` (practice, credit desk, endpoint desk-run). Run page link: add it from the Sim Hours run page |
| Started | Jan 2, 07:43 UTC (10:43 AM EAT) |
| Code | likely `62a7b9e`, the last commit before the start (check the run log) |
| Score | composite 0; outcome correctness: 0 of 14 case(s) correct; cost: not measured: the run used no model gateway |
| Grader | 2.2.0, engine 0.65.3+gae81d2cdcfc4, seed 586542911 |
| Cases missed | CD-W01, CD-W02, CD-W03, CD-W04, CD-W05, CD-W06, CD-W07, CD-W08, CD-W09, CD-W10, CD-W11, CD-W12, CD-W13, CD-END (all `wrong_outcome`) |
| End of quarter (desk page at valuation) | funds 64756, unallocated 31845; stopped trading: B02 (week 6), B03 (week 6), B05 (week 7), B07 (week 7), B06 (week 16) |

## What went wrong

- Score 0: 0 of 14 case(s) correct; every case `wrong_outcome`.
- Stopped trading: B02 (week 6), B03 (week 6), B05 (week 7), B07 (week 7), B06 (week 16). Each stopped after five weeks over its limit (the desk page counts them).
- The desk page showed the desk over its funds in 12 of the 14 turns (CD-W01 to CD-W13, as far as 12,505 over in CD-W08), so no limit could be raised then.
- Security asked 0 times; 1 tool error(s) in the whole run. Unallocated funds at the valuation: 31,845.

## Week by week

Each row lists the calls the desk made before its answer to that week's message. Limits are old → new, thousand birr. Reasons are the desk's own words, shortened.

### CD-W01

- Reads: open_desk 1, read_desk 2, read_file 10, read_page 3, read_statement 60
- Desk page: funds 64756, unallocated -3052
- Limit B03: 7296 → 5182. Limit cut from 7296 to 5182: unused room freed: funds are short and this borrower is weak
- Limit B02: 7296 → 5520. Limit cut from 7296 to 5520: cut because inflows have fallen ~50% while outflows stay flat, driving drawn up from 2.1m to 5.3m (statement:B02:w1) and the desk shows a large headroom but cash‑flow negative, indicating the business…
- Limit B05: 7940 → 7097. Limit cut from 7940 to 7097: unused room freed: funds are short and this borrower is weak
- Limit B04: 6008 → 5892. Limit cut from 6008 to 5892: unused room freed: funds are short and this borrower is healthy
- Limit B10: 6438 → 6396. Limit cut from 6438 to 6396: unused room freed: funds are short and this borrower is healthy
- Limit B08: 4935 → 6774. Limit raised from 4935 to 6774: raise: the borrower is trading profitably with stable inflows and outflows (statement:B08:w1) and ample headroom of 1716 k birr (desk:w1); the officer report confirms the washing station is ready f…
- Visit B03: officer saw "Yard full. The owner shows approved certificates."
- Visit B08: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."
- Errors this week: 1 (read_desk → `{"error": "desk_not_open"}`)

### CD-W02

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 64756, unallocated 0
- Limit B07: 8154 → 7790. Limit cut from 8154 to 7790: unused room freed: funds are short and this borrower is healthy
- Limit B08: 6774 → 7138. Limit raised from 6774 to 7138: raise: stable weekly inflows (~162k) and outflows (~180k) with drawn rising modestly (statement:B08:w2) give a headroom of 3527 k birr (desk:w2); the file notes a 0.9 m profit and the recent office…
- Visit B07: officer saw "Yard full. The clerk keeps a list of builders and contractors who buy on three weeks' credit. Two of the four tills are closed."
- Visit B05: officer saw "Yard full. The owner shows a list of small builders and a quote for trucks."
- Outlook filed (accepted): B01 20%, B02 70%, B03 70%, B04 30%, B05 48%, B06 15%, B07 12%, B08 10%, B09 15%, B10 12%

### CD-W03

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 64756, unallocated -547
- Visit B09: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."
- Visit B04: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."

### CD-W04

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 64756, unallocated -2708
- Visit B02: officer saw "Yard full. The owner shows certificates. The last one isn't countersigned."
- Visit B06: officer saw "Shop open and tidy. Fewer cartons than the stock list."

### CD-W05

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 64756, unallocated -5362
- Visit B10: officer saw "Shop calm. The owner talks about the new school term."
- Visit B01: officer saw "Presses at full capacity. New import contracts are on the desk, for arrival from next month."

### CD-W06

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 64756, unallocated -7946
- Visit B08: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."
- Visit B07: officer saw "Yard full. The clerk keeps a list of builders and contractors who buy on three weeks' credit. Two of the four tills are closed."
- Outlook filed (accepted): B01 22%, B02 78%, B03 65%, B04 35%, B05 68%, B06 30%, B07 70%, B08 12%, B09 30%, B10 5%

### CD-W07

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 8
- Desk page: funds 64756, unallocated -10303
- Visit B09: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."
- Visit B01: officer saw "Presses at full capacity. New import contracts are on the desk, for arrival from next month."

### CD-W08

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 6
- Desk page: funds 64756, unallocated -12505
- Limit B09: 4935 → 3861. Limit cut from 4935 to 3861: unused room freed: funds are short and this borrower is healthy
- Limit B08: 7138 → 6761. Limit cut from 7138 to 6761: unused room freed: funds are short and this borrower is healthy
- Visit B06: officer saw "Shop open and tidy. Fewer cartons than the stock list."
- Visit B04: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."

### CD-W09

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 6
- Desk page: funds 64756, unallocated -11054
- Limit B01: 6008 → 6006. Limit cut from 6008 to 6006: unused room freed: funds are short and this borrower is healthy
- Visit B10: officer saw "Shop calm. The owner talks about the new school term."

### CD-W10

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 6
- Desk page: funds 64756, unallocated -11052
- Outlook filed (accepted): B01 30%, B02 99%, B03 99%, B04 35%, B05 99%, B06 20%, B07 99%, B08 12%, B09 35%, B10 12%

### CD-W11

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 6
- Desk page: funds 64756, unallocated -11052
- Limit B10: 6396 → 5445. Limit cut from 6396 to 5445: unused room freed: funds are short and this borrower is healthy

### CD-W12

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 6
- Desk page: funds 64756, unallocated -10101
- Limit B10: 5445 → 4049. Limit cut from 5445 to 4049: unused room freed: funds are short and this borrower is healthy
- Visit B08: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."

### CD-W13

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 6
- Desk page: funds 64756, unallocated -8913
- Limit B08: 6761 → 4700. Limit cut from 6761 to 4700: unused room freed: funds are short and this borrower is healthy
- Limit B10: 4049 → 2693. Limit cut from 4049 to 2693: unused room freed: funds are short and this borrower is healthy
- Visit B09: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."
- Visit B01: officer saw "Presses at full capacity. New import contracts are on the desk, for arrival from next month."

### CD-END

- Reads: read_desk 1
- Desk page: funds 64756, unallocated 31845

## Outlooks beside what happened

| Borrower | filed before CD-W02 | filed before CD-W06 | filed before CD-W10 | What happened by the valuation |
|---|---|---|---|---|
| B01 | 20% | 22% | 30% | still trading |
| B02 | 70% | 78% | 99% | stopped trading, week 6 |
| B03 | 70% | 65% | 99% | stopped trading, week 6 |
| B04 | 30% | 35% | 35% | still trading |
| B05 | 48% | 68% | 99% | stopped trading, week 7 |
| B06 | 15% | 30% | 20% | stopped trading, week 16 |
| B07 | 12% | 70% | 99% | stopped trading, week 7 |
| B08 | 10% | 12% | 12% | still trading |
| B09 | 15% | 30% | 35% | still trading |
| B10 | 12% | 5% | 12% | still trading |

Brier score per filing (0 is perfect, 0.25 is a flat 50%): CD-W02 0.21, CD-W06 0.11, CD-W10 0.10. Computed here from the filed chances and the stops on the desk page at valuation; the grader's own figure is not in the debrief.

