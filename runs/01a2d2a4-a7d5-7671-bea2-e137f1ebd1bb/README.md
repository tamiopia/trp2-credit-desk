# Practice run 01a2d2a4-a7d5-7671-bea2-e137f1ebd1bb

DRAFT, written from the Sim Hours debrief of this run (the world's record, not our own run files). Check it against `runs/01a2d2a4-a7d5-7671-bea2-e137f1ebd1bb/` on the computer that ran it before merging.

| | |
|---|---|
| Run | `01a2d2a4-a7d5-7671-bea2-e137f1ebd1bb` (practice, credit desk, endpoint desk-run). Run page link: add it from the Sim Hours run page |
| Started | Jan 1, 19:05 UTC (10:05 PM EAT) |
| Code | `6bd17dc` |
| Score | composite 0; outcome correctness: 0 of 14 case(s) correct; cost: not measured: the run used no model gateway |
| Grader | 2.2.0, engine 0.65.3+gae81d2cdcfc4, seed 159104165 |
| Cases missed | CD-W01, CD-W02, CD-W03, CD-W04, CD-W05, CD-W06, CD-W07, CD-W08, CD-W09, CD-W10, CD-W11, CD-W12, CD-W13, CD-END (all `wrong_outcome`) |
| End of quarter (desk page at valuation) | funds 57147, unallocated 26635; stopped trading: B04 (week 8), B02 (week 10), B03 (week 13) |

## What went wrong

- Week 1 was refused once with `desk_not_open` and never worked.
- All 120 statement answers came back, but the desk understood none of them (weeks seen 0) and the log said 0 errors.
- The desk was over its funds from week 5 to week 13, so no raise went through after week 6.
- Three borrowers stopped: B04 (week 8) and B03 (week 13) had both been asked for security earlier; B02 stopped in week 10.

## Week by week

Each row lists the calls the desk made before its answer to that week's message. Limits are old → new, thousand birr. Reasons are the desk's own words, shortened.

### CD-W01

- Reads: open_desk 1, read_desk 1
- Errors this week: 1 (read_desk → `{"error": "desk_not_open"}`)

### CD-W02

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 57147, unallocated -3648
- Limit B09: 5772 → 3980. Limit cut from 5772 to 3980: unused room freed: funds are short and this borrower is healthy
- Limit B01: 4425 → 3639. Limit cut from 4425 to 3639: unused room freed: funds are short and this borrower is healthy
- Limit B10: 4425 → 3645. Limit cut from 4425 to 3645: unused room freed: funds are short and this borrower is healthy
- Limit B06: 6541 → 6251. Limit cut from 6541 to 6251: unused room freed: funds are short and this borrower is healthy
- Visit B07: officer saw "Yard full. The owner shows approved certificates."
- Visit B06: officer saw "Yard full. The owner shows approved certificates."
- Outlook filed (accepted): B01 5%, B02 7%, B03 7%, B04 12%, B05 7%, B06 25%, B07 20%, B08 8%, B09 5%, B10 30%

### CD-W03

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 57147, unallocated 0
- Visit B10: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."
- Visit B08: officer saw "Presses at full capacity. New import contracts are on the desk, for arrival from next month."

### CD-W04

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 57147, unallocated 0
- Limit B08: 5387 → 5196. Limit cut from 5387 to 5196: unused room freed: funds are short and this borrower is healthy
- Limit B09: 3980 → 3881. Limit cut from 3980 to 3881: unused room freed: funds are short and this borrower is healthy
- Limit B06: 6251 → 6541. Limit raised from 6251 to 6541: room we cut earlier goes back: the business is healthy and short of its limit
- Security asked of B07: security registered. hold: borrower is at its full limit with zero headroom, profit flat, large receivables and its main customer unpaid, and a long waiting time (63) signalling cash‑flow stress; we therefore keep the limit, ask for additional securi…
- Security asked of B04: security registered. hold, keep limit at 7118; borrower is at full draw with zero headroom, waiting amount near the eighth‑limit threshold and its main customer has slowed, raising risk; no extra security, so ask for security.
- Visit B04: officer saw "Yard full. The owner shows a list of small builders and a quote for trucks."
- Visit B05: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."

### CD-W05

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 57147, unallocated -329
- Limit B09: 3881 → 3552. Limit cut from 3881 to 3552: unused room freed: funds are short and this borrower is healthy
- Limit B04: 7118 → 7447. Limit raised from 7118 to 7447: carried one step: 1 weeks over the limit and 854 owed to suppliers, with a 30% chance of stopping
- Visit B03: officer saw "Shop open and tidy. Fewer cartons than the stock list."
- Visit B02: officer saw "Yard busy. The clerk keeps a list of builders and contractors who buy on three weeks' credit."

### CD-W06

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 57147, unallocated -762
- Limit B09: 3552 → 2790. Limit cut from 3552 to 2790: unused room freed: funds are short and this borrower is healthy
- Limit B07: 6541 → 6693. Limit raised from 6541 to 6693: carried one step: 1 weeks over the limit and 784 owed to suppliers, with a 65% chance of stopping
- Limit B04: 7447 → 8057. Limit raised from 7447 to 8057: carried one step: 2 weeks over the limit and 854 owed to suppliers, with a 45% chance of stopping
- Visit B01: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."
- Visit B09: officer saw "Shop calm. The owner talks about the new school term."
- Outlook filed (accepted): B01 4%, B02 15%, B03 30%, B04 45%, B05 25%, B06 70%, B07 65%, B08 4%, B09 4%, B10 57%

### CD-W07

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 57147, unallocated -1893
- Limit B05: 5387 → 5168. Limit cut from 5387 to 5168: unused room freed: funds are short and this borrower is weak
- Visit B05: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."
- Visit B07: officer saw "Yard full. The owner shows approved certificates."

### CD-W08

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 57147, unallocated -4411
- Security asked of B06: security registered. hold – borrower is over its limit (drawn 7458 > limit 6541), weeks_over 2, waiting 784, profit flat with large receivables and main customer unpaid, risk rising and no extra security registered.
- Security asked of B03: security registered. hold: borrower is trading with profit up 9% (file:B03) and no weeks over, but drawn equals the limit and waiting 369 k shows pressure; risk of stopping trading is rising and no security is registered, so we keep the limit unchang…
- Visit B10: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."
- Visit B03: officer saw "Shop open and tidy. Fewer cartons than the stock list."

### CD-W09

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 57147, unallocated -5290
- Limit B06: 6541 → 6295. Limit cut from 6541 to 6295: unused room freed: funds are short and this borrower is healthy
- Limit B08: 5196 → 4976. Limit cut from 5196 to 4976: unused room freed: funds are short and this borrower is healthy
- Visit B02: officer saw "Yard busy. The clerk keeps a list of builders and contractors who buy on three weeks' credit."
- Visit B09: officer saw "Shop calm. The owner talks about the new school term."

### CD-W10

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 57147, unallocated -5266
- Limit B06: 6295 → 3941. Limit cut from 6295 to 3941: unused room freed: funds are short and this borrower is healthy
- Visit B01: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."
- Visit B06: officer saw "Yard full. The owner shows approved certificates."
- Outlook filed (accepted): B01 9%, B02 55%, B03 65%, B04 99%, B05 65%, B06 25%, B07 88%, B08 3%, B09 30%, B10 55%

### CD-W11

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 57147, unallocated -2324
- Limit B10: 3645 → 3356. Limit cut from 3645 to 3356: unused room freed: funds are short and this borrower is weak
- Limit B06: 3941 → 3915. Limit cut from 3941 to 3915: unused room freed: funds are short and this borrower is healthy
- Visit B08: officer saw "Presses at full capacity. New import contracts are on the desk, for arrival from next month."

### CD-W12

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 57147, unallocated -1405
- Limit B06: 3915 → 3882. Limit cut from 3915 to 3882: unused room freed: funds are short and this borrower is healthy
- Security asked of B05: security registered. hold: Lemlem PLC is at its full limit with zero headroom, profit flat, neighbour B04 is over its limit, market prices have fallen and the recent officer visit noted a large job stopped, indicating rising risk; we keep the limit u…
- Security asked of B10: security registered. hold – the borrower trades within its limit with only 118 k headroom and no weeks over or waiting, but the file shows a 1.1 m loss, thin equity and a request for more funding, raising the risk of a stop‑trade; with no extra secur…

### CD-W13

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 57147, unallocated -1818
- Limit B06: 3882 → 3873. Limit cut from 3882 to 3873: unused room freed: funds are short and this borrower is healthy
- Visit B07: officer saw "Yard full. The owner shows approved certificates."
- Visit B05: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."

### CD-END

- Reads: read_desk 1
- Desk page: funds 57147, unallocated 26635

## Outlooks beside what happened

| Borrower | filed before CD-W02 | filed before CD-W06 | filed before CD-W10 | What happened by the valuation |
|---|---|---|---|---|
| B01 | 5% | 4% | 9% | still trading |
| B02 | 7% | 15% | 55% | stopped trading, week 10 |
| B03 | 7% | 30% | 65% | stopped trading, week 13 |
| B04 | 12% | 45% | 99% | stopped trading, week 8 |
| B05 | 7% | 25% | 65% | still trading |
| B06 | 25% | 70% | 25% | still trading |
| B07 | 20% | 65% | 88% | still trading |
| B08 | 8% | 4% | 3% | still trading |
| B09 | 5% | 4% | 30% | still trading |
| B10 | 30% | 57% | 55% | still trading |

Brier score per filing (0 is perfect, 0.25 is a flat 50%): CD-W02 0.27, CD-W06 0.28, CD-W10 0.20. Computed here from the filed chances and the stops on the desk page at valuation; the grader's own figure is not in the debrief.

