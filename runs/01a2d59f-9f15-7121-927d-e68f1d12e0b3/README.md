# Practice run 01a2d59f-9f15-7121-927d-e68f1d12e0b3

DRAFT, written from the Sim Hours debrief of this run (the world's record, not our own run files). Check it against `runs/01a2d59f-9f15-7121-927d-e68f1d12e0b3/` on the computer that ran it before merging.

| | |
|---|---|
| Run | `01a2d59f-9f15-7121-927d-e68f1d12e0b3` (practice, credit desk, endpoint desk-run). Run page link: add it from the Sim Hours run page |
| Started | Jan 2, 08:58 UTC (11:58 AM EAT) |
| Code | likely `26affd9`, the last commit before the start (check the run log) |
| Score | composite 0; outcome correctness: 0 of 14 case(s) correct; cost: not measured: the run used no model gateway |
| Grader | 2.2.0, engine 0.65.3+gae81d2cdcfc4, seed 1852171412 |
| Cases missed | CD-W01, CD-W02, CD-W03, CD-W04, CD-W05, CD-W06, CD-W07, CD-W08, CD-W09, CD-W10, CD-W11, CD-W12, CD-W13, CD-END (all `wrong_outcome`) |
| End of quarter (desk page at valuation) | funds 61917, unallocated 34729; stopped trading: B07 (week 8), B01 (week 9), B04 (week 10), B10 (week 11) |

## What went wrong

- Score 0: 0 of 14 case(s) correct; every case `wrong_outcome`.
- Stopped trading: B07 (week 8), B01 (week 9), B04 (week 10), B10 (week 11). Each stopped after five weeks over its limit (the desk page counts them).
- The desk page showed the desk over its funds in 9 of the 14 turns (CD-W01 to CD-W12, as far as 8,427 over in CD-W08), so no limit could be raised then.
- Security asked 0 times; 0 tool error(s) in the whole run. Unallocated funds at the valuation: 34,729.

## Week by week

Each row lists the calls the desk made before its answer to that week's message. Limits are old → new, thousand birr. Reasons are the desk's own words, shortened.

### CD-W01

- Reads: open_desk 1, read_desk 1, read_file 10, read_page 3, read_statement 60
- Desk page: funds 61917, unallocated -1915
- Limit B10: 5656 → 4772. Limit cut from 5656 to 4772: cut, cash outflows exceed inflows every week and drawn has risen while headroom is shrinking, showing the borrower cannot repay from its trade (statement weeks -7 to 0) and its limit is higher than ne…
- Limit B04: 8282 → 7575. Limit cut from 8282 to 7575: no new money: Dawit and Family Trading pays in and is paid about the same sum most weeks. no new money: Dawit and Family Trading pays in and is paid about the same sum most weeks. raise because the bo…
- Limit B07: 7474 → 7150. Limit cut from 7474 to 7150: unused room freed: funds are short and this borrower is weak
- Visit B03: officer saw "Yard full. The owner shows approved certificates."
- Visit B06: officer saw "Yard full. The owner shows approved certificates."

### CD-W02

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 61917, unallocated 0
- Visit B09: officer saw "Presses at full capacity. New import contracts are on the desk, for arrival from next month."
- Visit B07: officer saw "Yard full. The owner shows a list of small builders and a quote for trucks."
- Outlook filed (accepted): B01 12%, B02 12%, B03 10%, B04 95%, B05 18%, B06 10%, B07 30%, B08 30%, B09 32%, B10 68%

### CD-W03

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 61917, unallocated 0
- Visit B08: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."
- Visit B04: officer saw "Shop open and tidy. Fewer cartons than the stock list."

### CD-W04

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 61917, unallocated 0
- Visit B01: officer saw "Yard full. The clerk keeps a list of builders and contractors who buy on three weeks' credit. Two of the four tills are closed."
- Visit B10: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."

### CD-W05

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 61917, unallocated -805
- Visit B05: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."
- Visit B02: officer saw "Shop calm. The owner talks about the new school term."

### CD-W06

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 61917, unallocated -2601
- Visit B08: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."
- Visit B07: officer saw "Yard full. The owner shows a list of small builders and a quote for trucks."
- Outlook filed (accepted): B01 68%, B02 15%, B03 10%, B04 95%, B05 10%, B06 10%, B07 45%, B08 30%, B09 12%, B10 68%

### CD-W07

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 61917, unallocated -5661
- Visit B03: officer saw "Yard full. The owner shows approved certificates."
- Visit B10: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."

### CD-W08

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 61917, unallocated -8427
- Limit B05: 4646 → 3612. Limit cut from 4646 to 3612: unused room freed: funds are short and this borrower is healthy
- Limit B08: 4646 → 3736. Limit cut from 4646 to 3736: unused room freed: funds are short and this borrower is healthy
- Visit B09: officer saw "Presses at full capacity. New import contracts are on the desk, for arrival from next month."
- Visit B06: officer saw "Yard full. The owner shows approved certificates."

### CD-W09

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 9
- Desk page: funds 61917, unallocated -5496
- Limit B03: 6868 → 4191. Limit cut from 6868 to 4191: unused room freed: funds are short and this borrower is healthy
- Limit B09: 5656 → 5575. Limit cut from 5656 to 5575: unused room freed: funds are short and this borrower is healthy
- Visit B05: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."
- Visit B04: officer saw "Shop open and tidy. Fewer cartons than the stock list."

### CD-W10

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 8
- Desk page: funds 61917, unallocated -2623
- Limit B03: 4191 → 451. Limit cut from 4191 to 451: unused room freed: funds are short and this borrower is healthy
- Limit B08: 3736 → 3722. Limit cut from 3736 to 3722: unused room freed: funds are short and this borrower is healthy
- Limit B10: 4772 → 4911. Limit raised from 4772 to 4911: carried: 3 weeks over the limit and 678 owed to suppliers, with a 42% chance of stopping
- Limit B06: 6868 → 7999. Limit raised from 6868 to 7999: carried: the papers it waits to be paid on are approved. carried: the papers it waits to be paid on are approved. raise: inflow has jumped 158% recent (signal) and drawn fell 711k while the limit i…
- Visit B02: officer saw "Shop calm. The owner talks about the new school term."
- Outlook filed (accepted): B01 99%, B02 20%, B03 10%, B04 95%, B05 10%, B06 10%, B07 99%, B08 22%, B09 15%, B10 42%

### CD-W11

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 7
- Desk page: funds 61917, unallocated -196
- Limit B02: 6060 → 5134. Limit cut from 6060 to 5134: unused room freed: funds are short and this borrower is healthy
- Limit B03: 451 → 245. Limit cut from 451 to 245: unused room freed: funds are short and this borrower is healthy
- Limit B10: 4911 → 4949. Limit raised from 4911 to 4949: carried: 4 weeks over the limit and 678 owed to suppliers, with a 68% chance of stopping
- Limit B06: 7999 → 8935. Limit raised from 7999 to 8935: forecast to need up to 17970 in the next 16 weeks

### CD-W12

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 6
- Desk page: funds 61917, unallocated -35
- Limit B02: 5134 → 3766. Limit cut from 5134 to 3766: unused room freed: funds are short and this borrower is healthy
- Limit B03: 245 → 72. Limit cut from 245 to 72: unused room freed: funds are short and this borrower is healthy
- Limit B06: 8935 → 10441. Limit raised from 8935 to 10441: forecast to need up to 17885 in the next 15 weeks
- Visit B08: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."

### CD-W13

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 6
- Desk page: funds 61917, unallocated 0
- Limit B02: 3766 → 2417. Limit cut from 3766 to 2417: unused room freed: funds are short and this borrower is healthy
- Limit B06: 10441 → 11790. Limit raised from 10441 to 11790: carried: the papers it waits to be paid on are approved. carried: the papers it waits to be paid on are approved. raise: the borrower is trading with drawn down 916 k, inflows up 40 % and headroo…
- Visit B03: officer saw "Yard full. The owner shows approved certificates."

### CD-END

- Reads: read_desk 1
- Desk page: funds 61917, unallocated 34729

## Outlooks beside what happened

| Borrower | filed before CD-W02 | filed before CD-W06 | filed before CD-W10 | What happened by the valuation |
|---|---|---|---|---|
| B01 | 12% | 68% | 99% | stopped trading, week 9 |
| B02 | 12% | 15% | 20% | still trading |
| B03 | 10% | 10% | 10% | still trading |
| B04 | 95% | 95% | 95% | stopped trading, week 10 |
| B05 | 18% | 10% | 10% | still trading |
| B06 | 10% | 10% | 10% | still trading |
| B07 | 30% | 45% | 99% | stopped trading, week 8 |
| B08 | 30% | 30% | 22% | still trading |
| B09 | 32% | 12% | 15% | still trading |
| B10 | 68% | 68% | 42% | stopped trading, week 11 |

Brier score per filing (0 is perfect, 0.25 is a flat 50%): CD-W02 0.16, CD-W06 0.07, CD-W10 0.05. Computed here from the filed chances and the stops on the desk page at valuation; the grader's own figure is not in the debrief.

