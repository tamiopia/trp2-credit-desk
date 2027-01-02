# Practice run 01a2d5ed-a46f-7239-8e68-673335ab1683

DRAFT, written from the Sim Hours debrief of this run (the world's record, not our own run files). Check it against `runs/01a2d5ed-a46f-7239-8e68-673335ab1683/` on the computer that ran it before merging.

| | |
|---|---|
| Run | `01a2d5ed-a46f-7239-8e68-673335ab1683` (practice, credit desk, endpoint desk-run). Run page link: add it from the Sim Hours run page |
| Started | Jan 2, 10:24 UTC (1:24 PM EAT) |
| Code | likely `2dec346`, the last commit before the start (check the run log) |
| Score | composite 0; outcome correctness: 0 of 14 case(s) correct; cost: not measured: the run used no model gateway |
| Grader | 2.2.0, engine 0.65.3+gae81d2cdcfc4, seed 815823442 |
| Cases missed | CD-W01, CD-W02, CD-W03, CD-W04, CD-W05, CD-W06, CD-W07, CD-W08, CD-W09, CD-W10, CD-W11, CD-W12, CD-W13, CD-END (all `wrong_outcome`) |
| End of quarter (desk page at valuation) | funds 60357, unallocated 35711; stopped trading: B01 (week 6), B03 (week 7), B10 (week 8), B06 (week 11) |

## What went wrong

- Score 0: 0 of 14 case(s) correct; every case `wrong_outcome`.
- Stopped trading: B01 (week 6), B03 (week 7), B10 (week 8), B06 (week 11). Each stopped after five weeks over its limit (the desk page counts them).
- The desk page showed the desk over its funds in 10 of the 14 turns (CD-W03 to CD-W12, as far as 8,790 over in CD-W08), so no limit could be raised then.
- Security asked 1 times; 0 tool error(s) in the whole run. Unallocated funds at the valuation: 35,711.

## Week by week

Each row lists the calls the desk made before its answer to that week's message. Limits are old → new, thousand birr. Reasons are the desk's own words, shortened.

### CD-W01

- Reads: open_desk 1, read_desk 1, read_file 10, read_page 3, read_statement 60
- Desk page: funds 60357, unallocated 891
- Limit B01: 6398 → 4610. Limit cut from 6398 to 4610: no new money: the papers it waits to be paid on aren't all approved. hold – inflow has dropped about 51% over the last four weeks while outflows stay around 1,120 k, pushing drawn up to 4,610 k despit…
- Limit B03: 7716 → 7057. Limit cut from 7716 to 7057: no new money: Mahlet Investment pays in and is paid about the same sum most weeks. no new money: Mahlet Investment pays in and is paid about the same sum most weeks. raise: the borrower is trading wit…
- Limit B07: 5269 → 5135. Limit cut from 5269 to 5135: unused room freed: funds are short and this borrower is healthy
- Limit B02: 4328 → 5137. Limit raised from 4328 to 5137: raise, because the borrower’s drawn amount fell sharply after a large inflow from Hamburg Coffee Importers (statement week 0) while the desk shows ample headroom (1505) and a strong inflow trend, i…
- Limit B09: 4328 → 6990. Limit raised from 4328 to 6990: raise: the borrower is trading with a limit of 4328 and drawn 2823, leaving 1505 headroom; drawn is rising but forecasted need (2853) stays well under the limit and the upcoming washed coffee seaso…
- Security asked of B03: security registered. no new money: Mahlet Investment pays in and is paid about the same sum most weeks. no new money: Mahlet Investment pays in and is paid about the same sum most weeks. raise: the borrower is trading with high utilization (91.5%) an…
- Visit B04: officer saw "Yard full. The owner shows approved certificates."
- Visit B01: officer saw "Yard full. The owner shows certificates. The last one isn't countersigned."

### CD-W02

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 60357, unallocated 1
- Limit B06: 7151 → 6310. Limit cut from 7151 to 6310: unused room freed: funds are short and this borrower is healthy
- Limit B02: 5137 → 5147. Limit raised from 5137 to 5147: raise, because the borrower’s drawn amount dropped from 3631.4 to 2822.1 after a large inflow from Hamburg Coffee Importers (statement week 0) and the desk shows ample headroom (2287) and a strong…
- Limit B08: 5269 → 6101. Limit raised from 5269 to 6101: raise: Genet PLC is trading well with drawn 4.9 M birr below its 5.27 M limit, headroom 372 k and inflows stable (+0.3%); forecasted need_path stays under a modest increase to 5.6 M, and the office…
- Visit B06: officer saw "Yard busy. The clerk keeps a list of builders and contractors who buy on three weeks' credit."
- Visit B08: officer saw "Presses at full capacity. New import contracts are on the desk, for arrival from next month."
- Outlook filed (accepted): B01 95%, B02 15%, B03 95%, B04 10%, B05 12%, B06 12%, B07 30%, B08 10%, B09 30%, B10 30%

### CD-W03

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 60357, unallocated -616
- Visit B10: officer saw "Yard full. The owner shows a list of small builders and a quote for trucks."
- Visit B09: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."

### CD-W04

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 60357, unallocated -1576
- Limit B05: 5646 → 5645. Limit cut from 5646 to 5645: unused room freed: funds are short and this borrower is healthy
- Visit B05: officer saw "Shop calm. The owner talks about the new school term."
- Visit B03: officer saw "Shop open and tidy. Fewer cartons than the stock list."

### CD-W05

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 60357, unallocated -3151
- Limit B05: 5645 → 5554. Limit cut from 5645 to 5554: unused room freed: funds are short and this borrower is healthy
- Visit B07: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."
- Visit B02: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."

### CD-W06

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 60357, unallocated -4950
- Visit B08: officer saw "Presses at full capacity. New import contracts are on the desk, for arrival from next month."
- Visit B01: officer saw "Yard full. The owner shows certificates. The last one isn't countersigned."
- Outlook filed (accepted): B01 95%, B02 10%, B03 70%, B04 10%, B05 8%, B06 30%, B07 45%, B08 30%, B09 20%, B10 68%

### CD-W07

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 9
- Desk page: funds 60357, unallocated -6973
- Visit B07: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."
- Visit B04: officer saw "Yard full. The owner shows approved certificates."

### CD-W08

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 8
- Desk page: funds 60357, unallocated -8790
- Limit B09: 6990 → 5841. Limit cut from 6990 to 5841: unused room freed: funds are short and this borrower is healthy
- Visit B06: officer saw "Yard busy. The clerk keeps a list of builders and contractors who buy on three weeks' credit."
- Visit B02: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."

### CD-W09

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 7
- Desk page: funds 60357, unallocated -7824
- Limit B04: 6398 → 4170. Limit cut from 6398 to 4170: unused room freed: funds are short and this borrower is healthy
- Visit B05: officer saw "Shop calm. The owner talks about the new school term."
- Visit B09: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."

### CD-W10

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 7
- Desk page: funds 60357, unallocated -6134
- Limit B04: 4170 → 615. Limit cut from 4170 to 615: unused room freed: funds are short and this borrower is healthy
- Limit B02: 5147 → 3265. Limit cut from 5147 to 3265: unused room freed: funds are short and this borrower is healthy
- Outlook filed (accepted): B01 99%, B02 10%, B03 99%, B04 10%, B05 30%, B06 65%, B07 68%, B08 30%, B09 12%, B10 99%

### CD-W11

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 7
- Desk page: funds 60357, unallocated -1290
- Limit B04: 615 → 413. Limit cut from 615 to 413: unused room freed: funds are short and this borrower is healthy

### CD-W12

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 6
- Desk page: funds 60357, unallocated -1663
- Limit B05: 5554 → 3781. Limit cut from 5554 to 3781: unused room freed: funds are short and this borrower is healthy
- Limit B04: 413 → 242. Limit cut from 413 to 242: unused room freed: funds are short and this borrower is healthy
- Limit B02: 3265 → 3546. Limit raised from 3265 to 3546: forecast to need up to 6922 in the next 15 weeks
- Visit B08: officer saw "Presses at full capacity. New import contracts are on the desk, for arrival from next month."

### CD-W13

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 6
- Desk page: funds 60357, unallocated 0
- Limit B05: 3781 → 2460. Limit cut from 3781 to 2460: unused room freed: funds are short and this borrower is healthy
- Limit B04: 242 → 102. Limit cut from 242 to 102: unused room freed: funds are short and this borrower is healthy
- Limit B02: 3546 → 5007. Limit raised from 3546 to 5007: forecast to need up to 8878 in the next 14 weeks
- Visit B07: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."
- Visit B04: officer saw "Yard full. The owner shows approved certificates."

### CD-END

- Reads: read_desk 1
- Desk page: funds 60357, unallocated 35711

## Outlooks beside what happened

| Borrower | filed before CD-W02 | filed before CD-W06 | filed before CD-W10 | What happened by the valuation |
|---|---|---|---|---|
| B01 | 95% | 95% | 99% | stopped trading, week 6 |
| B02 | 15% | 10% | 10% | still trading |
| B03 | 95% | 70% | 99% | stopped trading, week 7 |
| B04 | 10% | 10% | 10% | still trading |
| B05 | 12% | 8% | 30% | still trading |
| B06 | 12% | 30% | 65% | stopped trading, week 11 |
| B07 | 30% | 45% | 68% | still trading |
| B08 | 10% | 30% | 30% | still trading |
| B09 | 30% | 20% | 12% | still trading |
| B10 | 30% | 68% | 99% | stopped trading, week 8 |

Brier score per filing (0 is perfect, 0.25 is a flat 50%): CD-W02 0.15, CD-W06 0.10, CD-W10 0.08. Computed here from the filed chances and the stops on the desk page at valuation; the grader's own figure is not in the debrief.

