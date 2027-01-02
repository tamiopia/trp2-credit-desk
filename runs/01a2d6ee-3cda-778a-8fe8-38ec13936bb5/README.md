# Practice run 01a2d6ee-3cda-778a-8fe8-38ec13936bb5

DRAFT, written from the Sim Hours debrief of this run (the world's record, not our own run files). Check it against `runs/01a2d6ee-3cda-778a-8fe8-38ec13936bb5/` on the computer that ran it before merging.

| | |
|---|---|
| Run | `01a2d6ee-3cda-778a-8fe8-38ec13936bb5` (practice, credit desk, endpoint desk-run). Run page link: add it from the Sim Hours run page |
| Started | Jan 2, 15:04 UTC (6:04 PM EAT) |
| Code | `c6f7e96` (as RESULTS.md records it) |
| Score | composite 77; outcome correctness: 11 of 14 case(s) correct; cost: not measured: the run used no model gateway |
| Grader | 2.2.0, engine 0.65.3+gae81d2cdcfc4, seed 2142404341 |
| Cases missed | CD-W12, CD-W13, CD-END (all `wrong_outcome`) |
| End of quarter (desk page at valuation) | funds 57786, unallocated 24870; stopped trading: B08 (week 6), B02 (week 7), B03 (week 7) |

## What went wrong

- Score 77: 11 of 14 case(s) correct; missed CD-W12, CD-W13, CD-END, all `wrong_outcome`.
- Stopped trading: B08 (week 6), B02 (week 7), B03 (week 7). Each stopped after five weeks over its limit (the desk page counts them).
- The desk page never showed the desk over its funds.
- Security asked 2 times; 1 tool error(s) in the whole run. Unallocated funds at the valuation: 24,870.

## Week by week

Each row lists the calls the desk made before its answer to that week's message. Limits are old → new, thousand birr. Reasons are the desk's own words, shortened.

### CD-W12

- Reads: open_desk 1, read_desk 13, read_file 120, read_page 36, read_statement 154
- Desk page: funds 57786, unallocated 2
- Limit B08: 6650 → 4792. Limit cut from 6650 to 4792: no new money: the papers it waits to be paid on aren't all approved. code hold: model failed: groq:openai/gpt-oss-120b: model call failed after retries: Error code: 403 - {'error': {'message': 'Access…
- Limit B03: 7432 → 6161. Limit cut from 7432 to 6161: no new money: its walk-in sales go down a little every month. no new money: its walk-in sales go down a little every month. code hold: model failed: groq:openai/gpt-oss-120b: model call failed after r…
- Limit B07: 5476 → 4792. Limit cut from 5476 to 4792: room it doesn't need freed: it is forecast to need 4792
- Limit B02: 8019 → 7335. Limit cut from 8019 to 7335: no new money: Mahlet Investment pays in and is paid about the same sum most weeks. no new money: Mahlet Investment pays in and is paid about the same sum most weeks. code hold: model failed: groq:open…
- Limit B04: 4498 → 4036. Limit cut from 4498 to 4036: room it doesn't need freed: it is forecast to need 3032
- Limit B10: 5476 → 5173. Limit cut from 5476 to 5173: room it doesn't need freed: it is forecast to need 4703
- Limit B09: 6650 → 6836. Limit raised from 6650 to 6836: forecast to need 6215 in the next 3 weeks
- Limit B01: 7237 → 8293. Limit raised from 7237 to 8293: a first step of what it asked, to see in its account where the money goes before any more
- Limit B07: 4792 → 3586. Limit cut from 4792 to 3586: room it doesn't need freed: it is forecast to need 3586
- Limit B04: 4036 → 3376. Limit cut from 4036 to 3376: room it doesn't need freed: it is forecast to need 3069
- Limit B05: 4498 → 4119. Limit cut from 4498 to 4119: room it doesn't need freed: it is forecast to need 3052
- Limit B10: 5173 → 5469. Limit raised from 5173 to 5469: forecast to need 4972 in the next 3 weeks
- Limit B09: 6836 → 7437. Limit raised from 6836 to 7437: forecast to need 6761 in the next 3 weeks
- Limit B01: 8293 → 9641. Limit raised from 8293 to 9641: forecast to need 8765 in the next 3 weeks
- Limit B07: 3586 → 2381. Limit cut from 3586 to 2381: room it doesn't need freed: it is forecast to need 2326
- Limit B06: 5868 → 4707. Limit cut from 5868 to 4707: room it doesn't need freed: it is forecast to need 1508
- Limit B04: 3376 → 3413. Limit raised from 3376 to 3413: forecast to need 3103 in the next 3 weeks
- Limit B10: 5469 → 5530. Limit raised from 5469 to 5530: forecast to need 5028 in the next 3 weeks
- Limit B09: 7437 → 8100. Limit raised from 7437 to 8100: forecast to need 7364 in the next 3 weeks
- Limit B01: 9641 → 10606. Limit raised from 9641 to 10606: forecast to need 9932 in the next 3 weeks
- Limit B07: 2381 → 1178. Limit cut from 2381 to 1178: room it doesn't need freed: it is forecast to need 1151
- Limit B06: 4707 → 4010. Limit cut from 4707 to 4010: room it doesn't need freed: it is forecast to need 2621
- Limit B10: 5530 → 5321. Limit cut from 5530 to 5321: room it doesn't need freed: it is forecast to need 5034
- Limit B04: 3413 → 3433. Limit raised from 3413 to 3433: forecast to need 3121 in the next 3 weeks
- Limit B01: 10606 → 10815. Limit raised from 10606 to 10815: forecast to need 12699 in the next 3 weeks
- Limit B09: 8100 → 8795. Limit raised from 8100 to 8795: forecast to need 7996 in the next 3 weeks
- Limit B07: 1178 → 353. Limit cut from 1178 to 353: room it doesn't need freed: it is forecast to need 321
- Limit B05: 4119 → 3451. Limit cut from 4119 to 3451: room it doesn't need freed: it is forecast to need 3137
- Limit B10: 5321 → 5006. Limit cut from 5321 to 5006: room it doesn't need freed: it is forecast to need 5053
- Limit B06: 4010 → 4050. Limit raised from 4010 to 4050: raise, the borrower is trading with ample headroom (limit 4010, drawn 1449) and stable inflows (~1050) versus outflows, a positive officer visit noting a calm shop, and a forecasted rise in cash ne…
- Limit B04: 3433 → 3474. Limit raised from 3433 to 3474: raise: stable weekly inflows (~145k) and profit with never‑late payments (file:B04) keep drawn 3061 below limit 3433, leaving 372 headroom and no weeks_over (desk:w5); officer visit confirms the wa…
- Limit B09: 8795 → 8888. Limit raised from 8795 to 8888: forecast to need 8627 in the next 3 weeks
- Limit B01: 10815 → 11130. Limit raised from 10815 to 11130: carried: the money given went into the business: Truck hire and delivery crews. carried: the money given went into the business: Truck hire and delivery crews. raise because the borrower is tradi…
- Limit B06: 4050 → 2869. Limit cut from 4050 to 2869: room it doesn't need freed: it is forecast to need 5159
- Limit B09: 8888 → 8776. Limit cut from 8888 to 8776: room it doesn't need freed: it is forecast to need 8580
- Limit B05: 3451 → 3422. Limit cut from 3451 to 3422: room it doesn't need freed: it is forecast to need 3193
- Limit B04: 3474 → 3447. Limit cut from 3474 to 3447: room it doesn't need freed: it is forecast to need 3206
- Limit B07: 353 → 344. Limit cut from 353 to 344: room it doesn't need freed: it is forecast to need 478
- Limit B01: 11130 → 11131. Limit raised from 11130 to 11131: carried: the money given went into the business: Truck hire and delivery crews. carried: the money given went into the business: Truck hire and delivery crews. raise: statement week5 shows inflow…
- Limit B01: 11131 → 9542. Limit cut from 11131 to 9542: room it doesn't need freed: it is forecast to need 9476
- Limit B04: 3447 → 3226. Limit cut from 3447 to 3226: room it doesn't need freed: it is forecast to need 3215
- Limit B05: 3422 → 3224. Limit cut from 3422 to 3224: room it doesn't need freed: it is forecast to need 3225
- Limit B09: 8776 → 8687. Limit cut from 8776 to 8687: room it doesn't need freed: it is forecast to need 8517
- Limit B07: 344 → 363. Limit raised from 344 to 363: raise because drawn is low at 217 k with 127 k headroom and the officer visit notes full capacity and new import contracts arriving next month, indicating the borrower can utilise a higher limit desp…
- Limit B10: 5006 → 5282. Limit raised from 5006 to 5282: forecast to need 5440 in the next 3 weeks
- Limit B06: 2869 → 3638. Limit raised from 2869 to 3638: raise: the borrower is at the limit (drawn 2812 vs limit 2869) after a seasonal inventory purchase, but inflows from Hana Wholesale and Mekelle Distributors remain steady around 1,050 k and the fil…
- Limit B09: 8687 → 4327. Limit cut from 8687 to 4327: room it doesn't need freed: it is forecast to need 3934
- Limit B04: 3226 → 3420. Limit raised from 3226 to 3420: raise – the borrower is at 98.6% of its limit with only 45 k headroom and the need_path forecast (statement:B04:w9) shows cash need will exceed the current limit within weeks; the upcoming washed‑c…
- Limit B01: 9542 → 9757. Limit raised from 9542 to 9757: carried: the money given went into the business: Truck hire and delivery crews. raise because inflow jumped 58% and drawn fell 784 while outflows dropped, new small customers and a truck purchase s…
- Limit B10: 5282 → 5530. Limit raised from 5282 to 5530: forecast to need 5701 in the next 3 weeks
- Limit B07: 363 → 620. Limit raised from 363 to 620: forecast to need 873 in the next 3 weeks, and lots that sell for more than they cost
- Limit B05: 3224 → 3535. Limit raised from 3224 to 3535: forecast to need 3288 in the next 3 weeks
- Limit B06: 3638 → 5729. Limit raised from 3638 to 5729: raise: the borrower is over its limit after a seasonal inventory purchase but has steady inflows from Hana Wholesale and Mekelle Distributors, a never‑late payment record and a calm officer visit,…
- Limit B09: 4327 → 622. Limit cut from 4327 to 622: room it doesn't need freed: it is forecast to need 566
- Limit B01: 9757 → 9431. Limit cut from 9757 to 9431: room it doesn't need freed: it is forecast to need 8574
- Limit B05: 3535 → 3865. Limit raised from 3535 to 3865: forecast to need 3790 up to the valuation
- Limit B10: 5530 → 5900. Limit raised from 5530 to 5900: forecast to need 5785 up to the valuation
- Limit B04: 3420 → 3882. Limit raised from 3420 to 3882: forecast to need 3807 up to the valuation
- Limit B06: 5729 → 6195. Limit raised from 5729 to 6195: raise: the borrower is at 98% of its limit after a seasonal inventory purchase but shows steady inflows from Hana Wholesale and Mekelle Distributors, never‑late payments and a calm officer visit, i…
- Limit B07: 620 → 3021. Limit raised from 620 to 3021: forecast to need 2624 up to the valuation, and lots that sell for more than they cost
- Limit B06: 6195 → 4922. Limit cut from 6195 to 4922: room it doesn't need freed: it is forecast to need 4475
- Limit B01: 9431 → 9099. Limit cut from 9431 to 9099: room it doesn't need freed: it is forecast to need 8272
- Limit B09: 622 → 409. Limit cut from 622 to 409: room it doesn't need freed: it is forecast to need 372
- Limit B04: 3882 → 3839. Limit cut from 3882 to 3839: room it doesn't need freed: it is forecast to need 3764
- Limit B10: 5900 → 6006. Limit raised from 5900 to 6006: forecast to need 5706 up to the valuation
- Limit B07: 3021 → 4778. Limit raised from 3021 to 4778: forecast to need 2863 up to the valuation, and lots that sell for more than they cost
- Limit B06: 4922 → 3689. Limit cut from 4922 to 3689: room it doesn't need freed: it is forecast to need 3354
- Limit B01: 9099 → 8759. Limit cut from 9099 to 8759: room it doesn't need freed: it is forecast to need 7963
- Limit B09: 409 → 228. Limit cut from 409 to 228: room it doesn't need freed: it is forecast to need 208
- Limit B10: 6006 → 5977. Limit cut from 6006 to 5977: room it doesn't need freed: it is forecast to need 5555
- Limit B05: 3865 → 3876. Limit raised from 3865 to 3876: forecast to need 3800 up to the valuation
- Limit B04: 3839 → 3939. Limit raised from 3839 to 3939: raise – the borrower is trading at 85% of its limit with 556 k headroom, outflows exceed inflows but the washing station is ready and a buyer contract is pending, indicating imminent cash inflows;…
- Limit B07: 4778 → 6449. Limit raised from 4778 to 6449: forecast to need 4171 up to the valuation, and lots that sell for more than they cost
- Security asked of B02: security registered. no new money: Mahlet Investment pays in and is paid about the same sum most weeks. no new money: Mahlet Investment pays in and is paid about the same sum most weeks. code hold: model failed: groq:openai/gpt-oss-120b: model call f…
- Security asked of B03: security registered. no new money: its walk-in sales go down a little every month. no new money: its walk-in sales go down a little every month. code hold: model failed: groq:openai/gpt-oss-120b: model call failed after retries: Error code: 403 - {'e…
- Visit B09: officer saw "Yard full. The owner shows approved certificates."
- Visit B08: officer saw "Yard full. The owner shows certificates. The last one isn't countersigned."
- Visit B01: officer saw "Yard full. The owner shows a list of small builders and a quote for trucks."
- Visit B07: officer saw "Presses at full capacity. New import contracts are on the desk, for arrival from next month."
- Visit B06: officer saw "Shop calm. The owner talks about the new school term."
- Visit B10: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."
- Visit B04: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."
- Visit B03: officer saw "Yard full. The clerk keeps a list of builders and contractors who buy on three weeks' credit. Two of the four tills are closed."
- Visit B05: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."
- Visit B02: officer saw "Shop open and tidy. Fewer cartons than the stock list."
- Visit B10: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."
- Visit B03: officer saw "Yard full. The clerk keeps a list of builders and contractors who buy on three weeks' credit. Two of the four tills are closed."
- Visit B07: officer saw "Presses at full capacity. New import contracts are on the desk, for arrival from next month."
- Visit B05: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."
- Visit B04: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."
- Visit B09: officer saw "Yard full. The owner shows approved certificates."
- Visit B06: officer saw "Shop calm. The owner talks about the new school term."
- Visit B01: officer saw "Yard full. The owner shows a list of small builders and a quote for trucks."
- Visit B10: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."
- Outlook filed (accepted): B01 10%, B02 99%, B03 99%, B04 35%, B05 10%, B06 12%, B07 68%, B08 99%, B09 8%, B10 68%
- Errors this week: 1 (read_desk → `{"error": "desk_not_open"}`)

### CD-W13

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 7
- Desk page: funds 57786, unallocated 3
- Limit B06: 3689 → 2293. Limit cut from 3689 to 2293: room it doesn't need freed: it is forecast to need 2249
- Limit B01: 8759 → 7781. Limit cut from 8759 to 7781: room it doesn't need freed: it is forecast to need 7629
- Limit B10: 5977 → 5584. Limit cut from 5977 to 5584: room it doesn't need freed: it is forecast to need 5475
- Limit B09: 228 → 75. Limit cut from 228 to 75: room it doesn't need freed: it is forecast to need 74
- Limit B04: 3939 → 3887. Limit cut from 3939 to 3887: room it doesn't need freed: it is forecast to need 3811
- Limit B05: 3876 → 3864. Limit cut from 3876 to 3864: room it doesn't need freed: it is forecast to need 3788
- Limit B07: 6449 → 9432. Limit raised from 6449 to 9432: raise: the borrower is trading at 84% of its limit with 1,003 k headroom, inflows are stable (~300 k) while outflows surged due to crude‑oil imports, and the officer visit (visit:B07:w13) reports f…
- Visit B07: officer saw "Presses at full capacity. New import contracts are on the desk, for arrival from next month."
- Visit B05: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."

### CD-END

- Reads: read_desk 1
- Desk page: funds 57786, unallocated 24870

## Outlooks beside what happened

| Borrower | filed before CD-W12 | What happened by the valuation |
|---|---|---|
| B01 | 10% | still trading |
| B02 | 99% | stopped trading, week 7 |
| B03 | 99% | stopped trading, week 7 |
| B04 | 35% | still trading |
| B05 | 10% | still trading |
| B06 | 12% | still trading |
| B07 | 68% | still trading |
| B08 | 99% | stopped trading, week 6 |
| B09 | 8% | still trading |
| B10 | 68% | still trading |

Brier score per filing (0 is perfect, 0.25 is a flat 50%): CD-W12 0.11. Computed here from the filed chances and the stops on the desk page at valuation; the grader's own figure is not in the debrief.

