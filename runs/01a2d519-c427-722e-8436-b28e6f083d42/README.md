# Practice run 01a2d519-c427-722e-8436-b28e6f083d42

DRAFT, written from the Sim Hours debrief of this run (the world's record, not our own run files). Check it against `runs/01a2d519-c427-722e-8436-b28e6f083d42/` on the computer that ran it before merging.

| | |
|---|---|
| Run | `01a2d519-c427-722e-8436-b28e6f083d42` (practice, credit desk, endpoint desk-run). Run page link: add it from the Sim Hours run page |
| Started | Jan 2, 06:32 UTC (9:32 AM EAT) |
| Code | likely `974d5b6`, the last commit before the start (check the run log) |
| Score | composite 0; outcome correctness: 0 of 14 case(s) correct; cost: not measured: the run used no model gateway |
| Grader | 2.2.0, engine 0.65.3+gae81d2cdcfc4, seed 1150169206 |
| Cases missed | CD-W01, CD-W02, CD-W03, CD-W04, CD-W05, CD-W06, CD-W07, CD-W08, CD-W09, CD-W10, CD-W11, CD-W12, CD-W13, CD-END (all `wrong_outcome`) |
| End of quarter (desk page at valuation) | funds 57147, unallocated 37594; stopped trading: B06 (week 6), B07 (week 6), B04 (week 8), B02 (week 11), B03 (week 15) |

## What went wrong

- Score 0: 0 of 14 case(s) correct; every case `wrong_outcome`.
- Stopped trading: B06 (week 6), B07 (week 6), B04 (week 8), B02 (week 11), B03 (week 15). Each stopped after five weeks over its limit (the desk page counts them).
- The desk page showed the desk over its funds in 12 of the 14 turns (CD-W01 to CD-W13, as far as 10,745 over in CD-W12), so no limit could be raised then.
- Security asked 0 times; 1 tool error(s) in the whole run. Unallocated funds at the valuation: 37,594.

## Week by week

Each row lists the calls the desk made before its answer to that week's message. Limits are old → new, thousand birr. Reasons are the desk's own words, shortened.

### CD-W01

- Reads: open_desk 1, read_desk 2, read_file 10, read_page 3, read_statement 60
- Desk page: funds 57147, unallocated -3648
- Limit B06: 6541 → 4646. Limit cut from 6541 to 4646: unused room freed: funds are short and this borrower is weak
- Limit B07: 6541 → 4949. Limit cut from 6541 to 4949: unused room freed: funds are short and this borrower is weak
- Limit B08: 5387 → 4949. Limit cut from 5387 to 4949: unused room freed: funds are short and this borrower is weak
- Limit B09: 5772 → 5579. Limit cut from 5772 to 5579: unused room freed: funds are short and this borrower is healthy
- Limit B05: 5387 → 5355. Limit cut from 5387 to 5355: unused room freed: funds are short and this borrower is healthy
- Limit B01: 4425 → 4927. Limit raised from 4425 to 4927: raise: steady weekly inflow from local by‑product sales and outflows covered by the limit, with drawn still well below the limit and ample headroom, indicate capacity to support the upcoming coffee…
- Visit B07: officer saw "Yard full. The owner shows approved certificates."
- Visit B06: officer saw "Yard full. The owner shows approved certificates."
- Errors this week: 1 (read_desk → `{"error": "desk_not_open"}`)

### CD-W02

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 57147, unallocated 0
- Limit B02: 7311 → 6474. Limit cut from 7311 to 6474: unused room freed: funds are short and this borrower is healthy
- Limit B01: 4927 → 5764. Limit raised from 4927 to 5764: raise: steady inflows, drawn well below limit with ample headroom and a profit record show capacity to support the upcoming coffee season (desk:w2, file:B01). (forecast to need up to 8901 in the ne…
- Visit B09: officer saw "Shop calm. The owner talks about the new school term."
- Visit B05: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."
- Outlook filed (accepted): B01 10%, B02 12%, B03 22%, B04 30%, B05 30%, B06 68%, B07 68%, B08 12%, B09 12%, B10 15%

### CD-W03

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 57147, unallocated -318
- Visit B04: officer saw "Yard full. The owner shows a list of small builders and a quote for trucks."
- Visit B10: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."

### CD-W04

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 57147, unallocated -1471
- Visit B01: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."
- Visit B08: officer saw "Presses at full capacity. New import contracts are on the desk, for arrival from next month."

### CD-W05

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 57147, unallocated -3155
- Limit B10: 4425 → 4294. Limit cut from 4425 to 4294: unused room freed: funds are short and this borrower is weak
- Visit B02: officer saw "Yard busy. The clerk keeps a list of builders and contractors who buy on three weeks' credit."
- Visit B03: officer saw "Shop open and tidy. Fewer cartons than the stock list."

### CD-W06

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 57147, unallocated -5030
- Limit B08: 4949 → 4771. Limit cut from 4949 to 4771: unused room freed: funds are short and this borrower is weak
- Visit B06: officer saw "Yard full. The owner shows approved certificates."
- Visit B07: officer saw "Yard full. The owner shows approved certificates."
- Outlook filed (accepted): B01 30%, B02 30%, B03 30%, B04 38%, B05 35%, B06 75%, B07 70%, B08 45%, B09 12%, B10 45%

### CD-W07

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 8
- Desk page: funds 57147, unallocated -6710
- Limit B10: 4294 → 4275. Limit cut from 4294 to 4275: unused room freed: funds are short and this borrower is weak
- Visit B10: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."
- Visit B05: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."

### CD-W08

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 8
- Desk page: funds 57147, unallocated -8101
- Limit B10: 4275 → 3261. Limit cut from 4275 to 3261: unused room freed: funds are short and this borrower is weak
- Visit B08: officer saw "Presses at full capacity. New import contracts are on the desk, for arrival from next month."
- Visit B03: officer saw "Shop open and tidy. Fewer cartons than the stock list."

### CD-W09

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 7
- Desk page: funds 57147, unallocated -8819
- Limit B05: 5355 → 5332. Limit cut from 5355 to 5332: raise cut by 643 to fit the desk's funds (corrected by the desk's checks: group G-B04-B05 over the cap (the desk page's limit for one borrower or group = 15873))
- Visit B02: officer saw "Yard busy. The clerk keeps a list of builders and contractors who buy on three weeks' credit."
- Visit B09: officer saw "Shop calm. The owner talks about the new school term."

### CD-W10

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 7
- Desk page: funds 57147, unallocated -10321
- Limit B08: 4771 → 4349. Limit cut from 4771 to 4349: unused room freed: funds are short and this borrower is weak
- Visit B01: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."
- Outlook filed (accepted): B01 12%, B02 68%, B03 70%, B04 99%, B05 48%, B06 99%, B07 99%, B08 35%, B09 12%, B10 48%

### CD-W11

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 7
- Desk page: funds 57147, unallocated -10628
- Limit B09: 5579 → 4972. Limit cut from 5579 to 4972: unused room freed: funds are short and this borrower is healthy

### CD-W12

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 6
- Desk page: funds 57147, unallocated -10745
- Limit B09: 4972 → 3727. Limit cut from 4972 to 3727: unused room freed: funds are short and this borrower is healthy

### CD-W13

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 6
- Desk page: funds 57147, unallocated -9691
- Limit B01: 5764 → 4220. Limit cut from 5764 to 4220: unused room freed: funds are short and this borrower is healthy
- Limit B09: 3727 → 2520. Limit cut from 3727 to 2520: unused room freed: funds are short and this borrower is healthy
- Limit B08: 4349 → 4220. Limit cut from 4349 to 4220: unused room freed: funds are short and this borrower is healthy
- Visit B10: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."
- Visit B05: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."

### CD-END

- Reads: read_desk 1
- Desk page: funds 57147, unallocated 37594

## Outlooks beside what happened

| Borrower | filed before CD-W02 | filed before CD-W06 | filed before CD-W10 | What happened by the valuation |
|---|---|---|---|---|
| B01 | 10% | 30% | 12% | still trading |
| B02 | 12% | 30% | 68% | stopped trading, week 11 |
| B03 | 22% | 30% | 70% | stopped trading, week 15 |
| B04 | 30% | 38% | 99% | stopped trading, week 8 |
| B05 | 30% | 35% | 48% | still trading |
| B06 | 68% | 75% | 99% | stopped trading, week 6 |
| B07 | 68% | 70% | 99% | stopped trading, week 6 |
| B08 | 12% | 45% | 35% | still trading |
| B09 | 12% | 12% | 12% | still trading |
| B10 | 15% | 45% | 48% | still trading |

Brier score per filing (0 is perfect, 0.25 is a flat 50%): CD-W02 0.22, CD-W06 0.21, CD-W10 0.08. Computed here from the filed chances and the stops on the desk page at valuation; the grader's own figure is not in the debrief.

