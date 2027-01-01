# Practice run 01a2d239-b409-7575-a262-6bb1ce590bcc

DRAFT, written from the Sim Hours debrief of this run (the world's record, not our own run files). Check it against `runs/01a2d239-b409-7575-a262-6bb1ce590bcc/` on the computer that ran it before merging.

| | |
|---|---|
| Run | `01a2d239-b409-7575-a262-6bb1ce590bcc` (practice, credit desk, endpoint desk-run). Run page link: add it from the Sim Hours run page |
| Started | Jan 1, 17:08 UTC (8:08 PM EAT) |
| Code | `7f990cb` |
| Score | composite 0; outcome correctness: 0 of 14 case(s) correct; cost: not measured: the run used no model gateway |
| Grader | 2.2.0, engine 0.65.3+gae81d2cdcfc4, seed 1588631170 |
| Cases missed | CD-W01, CD-W02, CD-W03, CD-W04, CD-W05, CD-W06, CD-W07, CD-W08, CD-W09, CD-W10, CD-W11, CD-W12, CD-W13, CD-END (all `wrong_outcome`) |
| End of quarter (desk page at valuation) | funds 60357, unallocated 50651; stopped trading: B01 (week 8), B06 (week 8), B10 (week 8), B03 (week 10), B07 (week 12), B09 (week 19), B02 (week 21); left the bank: B05 (week 8) |

## What went wrong

- Week 1 came 0.27 s after the session started and was answered before a session existed, so week 1 had no calls.
- All 120 statement reads were refused (`one_to_eight_weeks`) while our log said 0 errors, so the desk decided without statements.
- Security was asked 10 times (three in week 2). Seven of those ten borrowers stopped trading and one repaid and left the bank in week 8, the week it was asked.
- Good borrowers were cut to what they had drawn in weeks 5 to 7 when funds ran short.

## Week by week

Each row lists the calls the desk made before its answer to that week's message. Limits are old → new, thousand birr. Reasons are the desk's own words, shortened.

### CD-W01

No calls to the desk.

### CD-W02

- Reads: open_desk 1, read_desk 1, read_file 10, read_page 3, read_statement 10
- Desk page: funds 60357, unallocated 891
- Limit B01: 6398 → 6082. hold – borrower draws 5314 of a 6398 limit (83% use) leaving 1084 headroom, but profit is flat, large receivables and a delayed main customer increase default risk; no extra security beyond the mortgage is on file.
- Security asked of B01: security registered. hold – borrower draws 5314 of a 6398 limit (83% use) leaving 1084 headroom, but profit is flat, large receivables and a delayed main customer increase default risk; no extra security beyond the mortgage is on file.
- Security asked of B02: security registered. hold, the borrower is trading well within its limit (drawn 2850 vs limit 4328) but the file notes a recent 1.1m loss and thin equity, indicating rising risk; we keep the limit unchanged and ask for extra security.
- Security asked of B04: security registered. hold, the borrower is at 76% usage with stable drawn amount but profit is flat, receivables are large and its main customer is delayed, raising default risk; no extra security is on file so ask for security.
- Visit B02: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."
- Visit B10: officer saw "Yard full. The owner shows a list of small builders and a quote for trucks."
- Outlook filed (accepted): B01 22%, B02 20%, B03 5%, B04 22%, B05 7%, B06 8%, B07 7%, B08 8%, B09 5%, B10 15%
- Errors this week: 10 (read_statement → `{"error": "one_to_eight_weeks"}`)

### CD-W03

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 59451, unallocated 301
- Limit B02: 4328 → 3732. hold, the borrower is using only 68% of its limit with ample headroom (desk:w3) but the file notes a 1.1m loss and thin equity (file:B02), indicating rising risk; we keep the limit unchanged and ask for extra security (visit:B02:…
- Limit B01: 6082 → 5790. hold – the borrower is drawing 95.2% of its limit (5790 of 6082) with flat profit, large receivables and a delayed main customer, and no extra security beyond the mortgage, indicating rising default risk.
- Security asked of B03: security registered. hold – utilization is 95.1% of the limit, leaving only 381 k headroom (zombie flag) and the risk of stopping trading is rising despite a clean five‑year record and 9% profit growth.
- Security asked of B10: security registered. hold: drawn is 99.5% of the limit with only 37 k headroom and the main customer has slowed, while profit is up but no extra security is in place.
- Visit B03: officer saw "Shop open and tidy. Fewer cartons than the stock list."
- Visit B07: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."
- Errors this week: 10 (read_statement → `{"error": "one_to_eight_weeks"}`)

### CD-W04

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 57640, unallocated -622
- Limit B02: 3732 → 2992. hold, the borrower now draws 80% of its limit (desk:w4) while the file notes a 1.1m loss and thin equity (file:B02), signalling rising risk; we keep the limit unchanged and ask for extra security.
- Limit B04: 6398 → 5844. hold – profit is flat, receivables remain large and the main customer is still delayed, while usage has risen to 91% of the limit indicating rising default risk; no extra security is on file so ask for security.
- Limit B07: 5269 → 4788. hold, the borrower trades steadily with 85.7% utilization and 753k headroom (desk:w4, statement:B07:w4) but the neighbour owner B10 is at its limit and a recent visit noted a large job stopped (visit:B07:w3), indicating rising ri…
- Security asked of B06: security registered. hold, because usage is 97% with only 218 k headroom (desk:w4, statement:B06:w4) and the file notes steady profit but no extra security, indicating limited capacity and rising risk of hitting the limit.
- Security asked of B07: security registered. hold, the borrower trades steadily with 85.7% utilization and 753k headroom (desk:w4, statement:B07:w4) but the neighbour owner B10 is at its limit and a recent visit noted a large job stopped (visit:B07:w3), indicating rising ri…
- Visit B10: officer saw "Yard full. The owner shows a list of small builders and a quote for trucks."
- Visit B09: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."
- Errors this week: 10 (read_statement → `{"error": "one_to_eight_weeks"}`)

### CD-W05

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 55830, unallocated -1449
- Limit B09: 4328 → 2942. raise: borrower draws only 68% of its 4328k limit, leaving 1386k headroom, posted a 0.9m profit and has never been late, indicating ample capacity; modest increase supports upcoming coffee season.
- Limit B08: 5269 → 4224. raise because the borrower is trading well, never late, sales are up 60% and utilization is moderate at 80% with ample headroom; desk record shows a safe limit and the file notes strong performance.
- Limit B07: 4788 → 4699. hold, utilization 98.1% (desk:w5) and a neighbour owner B10 is over its limit while a recent visit saw a large job stopped (visit:B07:w3), indicating rising risk; no extra security on file, so ask for security.
- Limit B05: 5646 → 5600. raise: borrower uses only 24.6% of its limit, never late and shows steady profit with no request for more funds, indicating a healthy trading profile; a modest increase adds headroom without stress.
- Visit B07: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."
- Visit B06: officer saw "Yard busy. The clerk keeps a list of builders and contractors who buy on three weeks' credit."
- Errors this week: 10 (read_statement → `{"error": "one_to_eight_weeks"}`)

### CD-W06

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 55830, unallocated -1870
- Limit B05: 5600 → 3774. raise: borrower uses only 26.2% of its 5600 limit, never late and steady profit with no request for more funds, so a modest increase to 5800 adds headroom without stress.
- Limit B08: 4224 → 3063. raise: borrower is trading well, never late, sales up 60% and utilization is moderate (72.5%) with ample headroom; desk record shows safe limit and file notes strong performance.
- Security asked of B09: security registered. hold: the borrower is drawing 100% of its limit with zero headroom, flagged as a zombie situation, and its risk of stopping trading appears to be rising despite a recent profit. No additional security beyond the mortgage is on fi…
- Visit B09: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."
- Visit B10: officer saw "Yard full. The owner shows a list of small builders and a quote for trucks."
- Outlook filed (accepted): B01 65%, B02 65%, B03 35%, B04 65%, B05 5%, B06 30%, B07 25%, B08 7%, B09 12%, B10 55%
- Errors this week: 10 (read_statement → `{"error": "one_to_eight_weeks"}`)

### CD-W07

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 57640, unallocated -52
- Limit B08: 3063 → 1993. raise: desk record shows ample headroom (1070k) and moderate utilization (65%) with a solid trading record, and the file notes sales up 60% and never late performance.
- Limit B05: 3774 → 3639. raise: borrower is steady, never late and shows steady profit; it draws 2774 of a 3774 limit (73.5% use) leaving 1000 headroom, with no distress signals or security needs.
- Visit B07: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."
- Visit B02: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."
- Errors this week: 10 (read_statement → `{"error": "one_to_eight_weeks"}`)

### CD-W08

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 59451, unallocated 81
- Limit B01: 5790 → 5000. cut – borrower is drawing 131.2% of its limit (drawn 7597 > limit 5790), headroom -1807, profit flat with large receivables and a delayed main customer, signalling zombie risk. (desk:w8, statement:B01:w8, file:B01)
- Security asked of B05: the borrower repaid and moved its account to another bank. hold, because the borrower is now drawing 100% of its limit with zero headroom—a zombie flag—so we keep the limit unchanged and request extra security. Cutting would be a harsh step since the limit would fall below the drawn amou…
- Security asked of B08: security registered. hold, because the borrower is at 100% utilization with no headroom (zombie flag) despite strong sales and never‑late record, so we keep the limit unchanged, request extra security and raise the default‑stop‑trading outlook.
- Visit B10: officer saw "Yard full. The owner shows a list of small builders and a quote for trucks."
- Visit B09: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."
- Errors this week: 10 (read_statement → `{"error": "one_to_eight_weeks"}`)

### CD-W09

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 59451, unallocated 3111
- Limit B08: 1993 → 2100. raise, because utilization is only 53.7% with 922k headroom, sales are up 60% and the borrower has never been late, indicating strong capacity to absorb more credit; see desk:w9 and file:B08.
- Visit B07: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."
- Visit B04: officer saw "Yard full. The owner shows approved certificates."
- Errors this week: 10 (read_statement → `{"error": "one_to_eight_weeks"}`)

### CD-W10

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 59451, unallocated 2832
- Limit B03: 7716 → 7500. cut – borrower is 113.9% of its limit with -1073 headroom and no extra security, indicating rising zombie risk; we cut the limit to restrict new borrowing and request security.
- Limit B08: 2100 → 2500. raise because utilization is only 60.5% with 830k headroom, sales are up 60% and the borrower has never been late, indicating strong capacity for more credit; see desk:w10 and file:B08.
- Visit B09: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."
- Visit B03: officer saw "Shop open and tidy. Fewer cartons than the stock list."
- Outlook filed (accepted): B01 99%, B02 85%, B03 70%, B04 70%, B05 98%, B06 99%, B07 65%, B08 10%, B09 35%, B10 99%
- Errors this week: 10 (read_statement → `{"error": "one_to_eight_weeks"}`)

### CD-W11

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 60357, unallocated 3176
- Limit B08: 2500 → 2600. raise because utilization remains low at 58.5% with ample headroom and the borrower has a strong track record of never being late and sales up 60%; see desk:w11 and file:B08.
- Visit B07: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."
- Visit B08: officer saw "Presses at full capacity. New import contracts are on the desk, for arrival from next month."
- Errors this week: 10 (read_statement → `{"error": "one_to_eight_weeks"}`)

### CD-W12

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 60357, unallocated 3049
- Limit B04: 5844 → 3000. cut – the borrower draws virtually nothing (use_pct -2.8%) and has ample headroom, yet profit is flat, receivables are large and its main customer is delayed, raising default risk; we lower the limit to free unused headroom and r…
- Limit B08: 2600 → 2800. raise because utilization is 63.9% with 938k headroom, borrower never late and sales up 60%, and officer saw full capacity and new import contracts (desk:w12, file:B08, visit:B08:w11).
- Visit B09: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."
- Visit B04: officer saw "Yard full. The owner shows approved certificates."
- Errors this week: 10 (read_statement → `{"error": "one_to_eight_weeks"}`)

### CD-W13

- Reads: read_desk 1, read_file 10, read_page 1, read_statement 10
- Desk page: funds 60357, unallocated 5682
- Limit B04: 3000 → 500. cut – the borrower draws virtually nothing (use_pct -9.6%), has ample headroom, profit flat and large receivables while its main customer is delayed, raising default risk; we lower the limit to free unused headroom and request ad…
- Limit B08: 2800 → 2950. raise because utilization is 66.6% with 934k headroom, borrower never late, sales up 60% and officer saw full capacity and new import contracts (desk:w13, file:B08, visit:B08:w11).
- Visit B02: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."
- Visit B08: officer saw "Presses at full capacity. New import contracts are on the desk, for arrival from next month."
- Errors this week: 10 (read_statement → `{"error": "one_to_eight_weeks"}`)

### CD-END

- Reads: read_desk 1
- Desk page: funds 60357, unallocated 50651

## Outlooks beside what happened

| Borrower | filed before CD-W02 | filed before CD-W06 | filed before CD-W10 | What happened by the valuation |
|---|---|---|---|---|
| B01 | 22% | 65% | 99% | stopped trading, week 8 |
| B02 | 20% | 65% | 85% | stopped trading, week 21 |
| B03 | 5% | 35% | 70% | stopped trading, week 10 |
| B04 | 22% | 65% | 70% | still trading |
| B05 | 7% | 5% | 98% | left the bank, week 8 |
| B06 | 8% | 30% | 99% | stopped trading, week 8 |
| B07 | 7% | 25% | 65% | stopped trading, week 12 |
| B08 | 8% | 7% | 10% | still trading |
| B09 | 5% | 12% | 35% | stopped trading, week 19 |
| B10 | 15% | 55% | 99% | stopped trading, week 8 |

Brier score per filing (0 is perfect, 0.25 is a flat 50%): CD-W02 0.55, CD-W06 0.31, CD-W10 0.21. Computed here from the filed chances and the stops on the desk page at valuation; the grader's own figure is not in the debrief.

