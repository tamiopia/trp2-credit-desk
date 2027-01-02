# Practice run 01a2d487-cebd-73cd-a8e3-080592db034a

DRAFT, written from the Sim Hours debrief of this run (the world's record, not our own run files). Check it against `runs/01a2d487-cebd-73cd-a8e3-080592db034a/` on the computer that ran it before merging.

| | |
|---|---|
| Run | `01a2d487-cebd-73cd-a8e3-080592db034a` (practice, credit desk, endpoint desk-run). Run page link: add it from the Sim Hours run page |
| Started | Jan 2, 03:53 UTC (6:53 AM EAT) |
| Code | `d62cd82` (the last commit before the start; check the run log) |
| Score | composite 0; outcome correctness: 0 of 14 case(s) correct; cost: not measured: the run used no model gateway |
| Grader | 2.2.0, engine 0.65.3+gae81d2cdcfc4, seed 536142857 |
| Cases missed | CD-W01, CD-W02, CD-W03, CD-W04, CD-W05, CD-W06, CD-W07, CD-W08, CD-W09, CD-W10, CD-W11, CD-W12, CD-W13, CD-END (all `wrong_outcome`) |
| End of quarter (desk page at valuation) | funds 64073, unallocated 46920; stopped trading: B02 (week 6), B09 (week 6), B08 (week 7), B03 (week 11), B04 (week 11), B01 (week 15) |

## What went wrong

- All 13 weeks were worked; the only tool error was one `desk_not_open` in week 1, and week 1 was then worked. All 14 cases are still `wrong_outcome`.
- No security was asked all quarter (the new rule in `5344eac`), and six borrowers still stopped: B02 and B09 (week 6), B08 (week 7), B03 and B04 (week 11), B01 (week 15). Each stopped after five weeks over its limit.
- Week 1 again cut B02 (6,759 to 4,801), B09 (6,759 to 5,114) and B08 (7,355 to 6,575); all three were over their limits by week 3 or 4 and stopped in week 6 or 7.
- B03 was cut three weeks running, 5,964 to 2,230, was over its limit on the desk page by week 8 and stopped in week 11.
- Week 1 and 3 raised B10 (4,572 to 10,176) and B07 (4,572 to 8,114). From week 3 to week 13 the desk was over its funds (as far as 12,335 over in week 10), so no limit could be raised: B01 and B04 were never raised, went over their limits and stopped.
- At the valuation 46,920 of the funds were unused.

## Week by week

Each row lists the calls the desk made before its answer to that week's message. Limits are old → new, thousand birr. Reasons are the desk's own words, shortened.

### CD-W01

- Reads: open_desk 1, read_desk 2, read_file 10, read_page 3, read_statement 60
- Desk page: funds 64073, unallocated 1256
- Limit B02: 6759 → 4801. Limit cut from 6759 to 4801: unused room freed: funds are short and this borrower is weak
- Limit B09: 6759 → 5114. Limit cut from 6759 to 5114: cut: inflow fell 52% over recent weeks while drawn rose sharply to 4870, outflows exceed inflows each week and drawn is near the limit, zombie flag indicates cash‑burn; records statement:B09:w1 and de…
- Limit B03: 5964 → 5056. Limit cut from 5964 to 5056: unused room freed: funds are short and this borrower is healthy
- Limit B08: 7355 → 6575. Limit cut from 7355 to 6575: unused room freed: funds are short and this borrower is weak
- Limit B10: 4572 → 7577. Limit raised from 4572 to 7577: forecast to need up to 6889 in the next 3 weeks
- Limit B07: 4572 → 8114. Limit raised from 4572 to 8114: forecast to need up to 7376 in the next 3 weeks
- Visit B09: officer saw "Yard full. The owner shows certificates. The last one isn't countersigned."
- Visit B08: officer saw "Yard full. The owner shows a list of small builders and a quote for trucks."
- Errors this week: 1 (read_desk → `{"error": "desk_not_open"}`)

### CD-W02

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 64073, unallocated 0
- Limit B03: 5056 → 3747. Limit cut from 5056 to 3747: unused room freed: funds are short and this borrower is healthy
- Limit B02: 4801 → 4864. Limit raised from 4801 to 4864: carried: 0 weeks over the limit and 346 owed to suppliers, with a 55% chance of stopping
- Limit B09: 5114 → 5466. Limit raised from 5114 to 5466: carried: 0 weeks over the limit and 501 owed to suppliers, with a 68% chance of stopping (corrected by the desk's checks: total funds in use over 64073)
- Limit B06: 5566 → 6460. Limit raised from 5566 to 6460: raise – Getachew Trading is trading within its limit with 424 headroom, never late and sales up 60%; inflows remain strong despite a slight dip and the forecast shows rising funding needs, so a mod…
- Visit B10: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."
- Visit B07: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."
- Outlook filed (accepted): B01 30%, B02 55%, B03 12%, B04 12%, B05 30%, B06 12%, B07 30%, B08 42%, B09 68%, B10 30%

### CD-W03

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 64073, unallocated -120
- Limit B03: 3747 → 2230. Limit cut from 3747 to 2230: unused room freed: funds are short and this borrower is healthy
- Limit B07: 8114 → 6912. Limit cut from 8114 to 6912: unused room freed: funds are short and this borrower is weak
- Limit B09: 5466 → 5522. Limit raised from 5466 to 5522: carried: 1 weeks over the limit and 811 owed to suppliers, with a 68% chance of stopping
- Limit B02: 4864 → 4928. Limit raised from 4864 to 4928: carried: 1 weeks over the limit and 811 owed to suppliers, with a 70% chance of stopping
- Limit B10: 7577 → 10176. Limit raised from 7577 to 10176: forecast to need up to 11460 in the next 3 weeks (corrected by the desk's checks: total funds in use over 64073)
- Visit B05: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."
- Visit B03: officer saw "Shop calm. The owner talks about the new school term."

### CD-W04

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 64073, unallocated -1704
- Limit B05: 5566 → 5531. Limit cut from 5566 to 5531: unused room freed: funds are short and this borrower is healthy
- Visit B02: officer saw "Yard full. The owner shows approved certificates."
- Visit B06: officer saw "Presses at full capacity. New import contracts are on the desk, for arrival from next month."

### CD-W05

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 64073, unallocated -3827
- Visit B01: officer saw "Shop open and tidy. Fewer cartons than the stock list."
- Visit B10: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."

### CD-W06

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 64073, unallocated -5992
- Visit B04: officer saw "Yard busy. The clerk keeps a list of builders and contractors who buy on three weeks' credit."
- Visit B05: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."
- Outlook filed (accepted): B01 45%, B02 65%, B03 30%, B04 45%, B05 30%, B06 30%, B07 20%, B08 68%, B09 68%, B10 40%

### CD-W07

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 8
- Desk page: funds 64073, unallocated -8085
- Limit B06: 6460 → 5808. Limit cut from 6460 to 5808: unused room freed: funds are short and this borrower is healthy
- Visit B01: officer saw "Shop open and tidy. Fewer cartons than the stock list."
- Visit B08: officer saw "Yard full. The owner shows a list of small builders and a quote for trucks."

### CD-W08

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 7
- Desk page: funds 64073, unallocated -9612
- Limit B07: 6912 → 6158. Limit cut from 6912 to 6158: unused room freed: funds are short and this borrower is healthy
- Visit B06: officer saw "Presses at full capacity. New import contracts are on the desk, for arrival from next month."
- Visit B07: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."

### CD-W09

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 7
- Desk page: funds 64073, unallocated -11701
- Limit B06: 5808 → 4859. Limit cut from 5808 to 4859: unused room freed: funds are short and this borrower is healthy
- Visit B04: officer saw "Yard busy. The clerk keeps a list of builders and contractors who buy on three weeks' credit."
- Visit B03: officer saw "Shop calm. The owner talks about the new school term."

### CD-W10

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 7
- Desk page: funds 64073, unallocated -12335
- Limit B10: 10176 → 8184. Limit cut from 10176 to 8184: unused room freed: funds are short and this borrower is healthy
- Outlook filed (accepted): B01 45%, B02 99%, B03 30%, B04 68%, B05 68%, B06 20%, B07 10%, B08 99%, B09 99%, B10 15%

### CD-W11

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 7
- Desk page: funds 64073, unallocated -9977
- Limit B10: 8184 → 5350. Limit cut from 8184 to 5350: unused room freed: funds are short and this borrower is healthy
- Visit B10: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."

### CD-W12

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 5
- Desk page: funds 64073, unallocated -6461
- Limit B10: 5350 → 2423. Limit cut from 5350 to 2423: unused room freed: funds are short and this borrower is healthy
- Visit B05: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."

### CD-W13

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 5
- Desk page: funds 64073, unallocated -3710
- Limit B07: 6158 → 4340. Limit cut from 6158 to 4340: unused room freed: funds are short and this borrower is healthy
- Visit B01: officer saw "Shop open and tidy. Fewer cartons than the stock list."

### CD-END

- Reads: read_desk 1
- Desk page: funds 64073, unallocated 46920

## Outlooks beside what happened

| Borrower | filed before CD-W02 | filed before CD-W06 | filed before CD-W10 | What happened by the valuation |
|---|---|---|---|---|
| B01 | 30% | 45% | 45% | stopped trading, week 15 |
| B02 | 55% | 65% | 99% | stopped trading, week 6 |
| B03 | 12% | 30% | 30% | stopped trading, week 11 |
| B04 | 12% | 45% | 68% | stopped trading, week 11 |
| B05 | 30% | 30% | 68% | still trading |
| B06 | 12% | 30% | 20% | still trading |
| B07 | 30% | 20% | 10% | still trading |
| B08 | 42% | 68% | 99% | stopped trading, week 7 |
| B09 | 68% | 68% | 99% | stopped trading, week 6 |
| B10 | 30% | 40% | 15% | still trading |

Brier score per filing (0 is perfect, 0.25 is a flat 50%): CD-W02 0.30, CD-W06 0.18, CD-W10 0.14. Computed here from the filed chances and the stops on the desk page at valuation; the grader's own figure is not in the debrief.

