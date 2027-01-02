# Practice run 01a2d653-0657-717c-adf2-1115a0161ea2

DRAFT, written from the Sim Hours debrief of this run (the world's record, not our own run files). Check it against `runs/01a2d653-0657-717c-adf2-1115a0161ea2/` on the computer that ran it before merging.

| | |
|---|---|
| Run | `01a2d653-0657-717c-adf2-1115a0161ea2` (practice, credit desk, endpoint desk-run). Run page link: add it from the Sim Hours run page |
| Started | Jan 2, 12:14 UTC (3:14 PM EAT) |
| Code | `4bbf664` (as RESULTS.md records it) |
| Score | composite 77; outcome correctness: 11 of 14 case(s) correct; cost: not measured: the run used no model gateway |
| Grader | 2.2.0, engine 0.65.3+gae81d2cdcfc4, seed 1372991117 |
| Cases missed | CD-W12, CD-W13, CD-END (all `wrong_outcome`) |
| End of quarter (desk page at valuation) | funds 65764, unallocated 26544; stopped trading: B04 (week 6), B09 (week 6), B08 (week 7) |

## What went wrong

- Score 77: 11 of 14 case(s) correct; missed CD-W12, CD-W13, CD-END, all `wrong_outcome`.
- Stopped trading: B04 (week 6), B09 (week 6), B08 (week 7). Each stopped after five weeks over its limit (the desk page counts them).
- The desk page never showed the desk over its funds.
- Security asked 2 times; 0 tool error(s) in the whole run. Unallocated funds at the valuation: 26,544.

## Week by week

Each row lists the calls the desk made before its answer to that week's message. Limits are old → new, thousand birr. Reasons are the desk's own words, shortened.

### CD-W12

- Reads: open_desk 1, read_desk 12, read_file 120, read_page 36, read_statement 153
- Desk page: funds 65764, unallocated 3
- Limit B04: 7371 → 5311. Limit cut from 7371 to 5311: no new money: the papers it waits to be paid on aren't all approved. hold, cash inflows collapsed from ~1200 to ~580 while outflows stay ~1300, drawing the balance to 5311 and eroding headroom; the st…
- Limit B09: 8238 → 6829. Limit cut from 8238 to 6829: no new money: its walk-in sales go down a little every month. no new money: its walk-in sales go down a little every month. hold – the borrower is trading with 83% utilization, a comfortable headroom…
- Limit B03: 6070 → 5311. Limit cut from 6070 to 5311: room it doesn't need freed: it is forecast to need 5311
- Limit B08: 8888 → 8130. Limit cut from 8888 to 8130: no new money: Dawit and Family Trading pays in and is paid about the same sum most weeks. no new money: Dawit and Family Trading pays in and is paid about the same sum most weeks. raise: steady weekly…
- Limit B05: 7371 → 7491. Limit raised from 7371 to 7491: forecast to need 6810 in the next 3 weeks
- Limit B07: 8021 → 9191. Limit raised from 8021 to 9191: raise: inflow has fallen while outflows stay steady, drawing the limit up to 6829 and leaving only 1192 headroom; need_path forecasts a need of about 500 more this week, and the file notes 14% prof…
- Limit B03: 5311 → 3965. Limit cut from 5311 to 3965: room it doesn't need freed: it is forecast to need 3965
- Limit B05: 7491 → 8178. Limit raised from 7491 to 8178: forecast to need 7435 in the next 3 weeks
- Limit B07: 9191 → 10477. Limit raised from 9191 to 10477: forecast to need 9525 in the next 3 weeks
- Limit B03: 3965 → 2653. Limit cut from 3965 to 2653: room it doesn't need freed: it is forecast to need 2592
- Limit B10: 4986 → 3822. Limit cut from 4986 to 3822: room it doesn't need freed: it is forecast to need 3436
- Limit B06: 6070 → 5940. Limit cut from 6070 to 5940: room it doesn't need freed: it is forecast to need 5400
- Limit B05: 8178 → 8957. Limit raised from 8178 to 8957: forecast to need 8143 in the next 3 weeks
- Limit B07: 10477 → 11856. Limit raised from 10477 to 11856: forecast to need 10779 in the next 3 weeks
- Limit B02: 6504 → 3125. Limit cut from 6504 to 3125: room it doesn't need freed: it is forecast to need 2842
- Limit B03: 2653 → 1357. Limit cut from 2653 to 1357: room it doesn't need freed: it is forecast to need 1326
- Limit B01: 4986 → 4362. Limit cut from 4986 to 4362: room it doesn't need freed: it is forecast to need 3455
- Limit B10: 3822 → 3812. Limit cut from 3822 to 3812: room it doesn't need freed: it is forecast to need 3466
- Limit B07: 11856 → 11875. Limit raised from 11856 to 11875: forecast to need 13603 in the next 3 weeks (corrected by the desk's checks: group G-B06-B07 over the cap (the desk page's limit for one borrower or group = 17886))
- Limit B06: 5940 → 6011. Limit raised from 5940 to 6011: forecast to need 5465 in the next 3 weeks
- Limit B05: 8957 → 9737. Limit raised from 8957 to 9737: forecast to need 8853 in the next 3 weeks
- Limit B03: 1357 → 461. Limit cut from 1357 to 461: room it doesn't need freed: it is forecast to need 452
- Limit B01: 4362 → 3780. Limit cut from 4362 to 3780: room it doesn't need freed: it is forecast to need 3509
- Limit B10: 3812 → 3783. Limit cut from 3812 to 3783: room it doesn't need freed: it is forecast to need 3528
- Limit B05: 9737 → 9728. Limit cut from 9737 to 9728: room it doesn't need freed: it is forecast to need 9538
- Limit B06: 6011 → 6010. Limit cut from 6011 to 6010: room it doesn't need freed: it is forecast to need 5714
- Limit B07: 11875 → 11876. Limit raised from 11875 to 11876: carried: the money given went into the business: Truck hire and delivery crews. carried: the money given went into the business: Truck hire and delivery crews. raise, because inflows have begun t…
- Limit B02: 3125 → 3536. Limit raised from 3125 to 3536: raise – steady inflows from Hana Wholesale and Mekelle Distributors and a large headroom (1519) but the forecasted need (need_path first value 1676.6) exceeds it, so a modest limit increase to 3300…
- Limit B02: 3536 → 3025. Limit cut from 3536 to 3025: room it doesn't need freed: it is forecast to need 5903
- Limit B06: 6010 → 5883. Limit cut from 6010 to 5883: cut – inflow fell 7% while outflows exceed inflow, drawn rose 560 k to 5 535 k leaving only 475 k headroom; forecast need exceeds the 6 010 k limit next week and a large job was stopped (visit week 3)…
- Limit B01: 3780 → 3809. Limit raised from 3780 to 3809: forecast to need 3542 in the next 3 weeks
- Limit B05: 9728 → 9770. Limit raised from 9728 to 9770: forecast to need 9533 in the next 3 weeks
- Limit B10: 3783 → 3836. Limit raised from 3783 to 3836: forecast to need 3551 in the next 3 weeks
- Limit B07: 11876 → 12003. Limit raised from 11876 to 12003: carried: the money given went into the business: Truck hire and delivery crews. raise, because inflows have risen 20% and new small‑customer sales and a full yard indicate expanding trade (statem…
- Limit B03: 461 → 619. Limit raised from 461 to 619: raise – drawn balance fell to 162 k well below the 461 k limit, inflows have rebounded to about 1.44 m while outflows stay low, and the officer saw presses at full capacity with new import contracts,…
- Limit B07: 12003 → 10905. Limit cut from 12003 to 10905: room it doesn't need freed: it is forecast to need 11104
- Limit B03: 619 → 479. Limit cut from 619 to 479: room it doesn't need freed: it is forecast to need 746
- Limit B10: 3836 → 3736. Limit cut from 3836 to 3736: room it doesn't need freed: it is forecast to need 3591
- Limit B05: 9770 → 9718. Limit cut from 9770 to 9718: room it doesn't need freed: it is forecast to need 9528
- Limit B01: 3809 → 3851. Limit raised from 3809 to 3851: forecast to need 3555 in the next 3 weeks
- Limit B02: 3025 → 4847. Limit raised from 3025 to 4847: raise – the borrower is at its limit with zero headroom, but inflows from Hana Wholesale and Mekelle Distributors remain steady (~560 each) and the statement shows a seasonal spike in outflows (ter…
- Limit B07: 10905 → 10457. Limit cut from 10905 to 10457: room it doesn't need freed: it is forecast to need 10252
- Limit B01: 3851 → 3604. Limit cut from 3851 to 3604: room it doesn't need freed: it is forecast to need 3616
- Limit B10: 3736 → 3622. Limit cut from 3736 to 3622: room it doesn't need freed: it is forecast to need 3643
- Limit B05: 9718 → 9757. Limit raised from 9718 to 9757: carried: the papers it waits to be paid on are approved. carried: the papers it waits to be paid on are approved. raise, because cash inflows remain positive but have slipped ~3% while outflows ros…
- Limit B02: 4847 → 5419. Limit raised from 4847 to 5419: raise – inflows from Hana Wholesale and Mekelle Distributors stay steady (~560 each) while outflows this week reflect a seasonal stock build‑up; the forecasted need_path exceeds the current limit a…
- Limit B05: 9757 → 5072. Limit cut from 9757 to 5072: room it doesn't need freed: it is forecast to need 4611
- Limit B03: 479 → 720. Limit raised from 479 to 720: forecast to need 987 in the next 3 weeks, and lots that sell for more than they cost
- Limit B01: 3604 → 4021. Limit raised from 3604 to 4021: forecast to need 3656 in the next 3 weeks
- Limit B10: 3622 → 4049. Limit raised from 3622 to 4049: raise: stable weekly inflows around 160k (desk:w9) and a 0.9m profit in the last accounts (file:B10) together with the washing‑station contract ready (visit:B10:w8) give confidence the borrower can…
- Limit B07: 10457 → 10952. Limit raised from 10457 to 10952: carried: the money given went into the business: Truck hire and delivery crews. carried: the money given went into the business: Truck hire and delivery crews. raise: inflows jumped 59% and drawn…
- Limit B02: 5419 → 8523. Limit raised from 5419 to 8523: raise – steady inflows from Hana Wholesale and Mekelle Distributors (~560 k each) while outflows this week reflect a seasonal stock build‑up and a waiting amount of 764 k birr; the forecasted need_…
- Limit B05: 5072 → 992. Limit cut from 5072 to 992: room it doesn't need freed: it is forecast to need 902
- Limit B07: 10952 → 10621. Limit cut from 10952 to 10621: room it doesn't need freed: it is forecast to need 9656
- Limit B03: 720 → 872. Limit raised from 720 to 872: forecast to need 2849 up to the valuation, and lots that sell for more than they cost
- Limit B10: 4049 → 4293. Limit raised from 4049 to 4293: forecast to need 4209 up to the valuation
- Limit B06: 5883 → 6203. Limit raised from 5883 to 6203: forecast to need 6435 up to the valuation
- Limit B01: 4021 → 4486. Limit raised from 4021 to 4486: carried: the papers it waits to be paid on are approved. raise because drawn is stable at 3574 with 447 headroom, inflow has held at 162 and the week‑7 officer visit reported a ready washing statio…
- Limit B02: 8523 → 11752. Limit raised from 8523 to 11752: raise – steady inflows from Hana Wholesale and Mekelle Distributors (~560 k each) and a stable drawn level with 2.3 m headroom, but the forecasted need_path shows required funding rising above the…
- Limit B02: 11752 → 5563. Limit cut from 11752 to 5563: room it doesn't need freed: it is forecast to need 5058
- Limit B07: 10621 → 10281. Limit cut from 10621 to 10281: room it doesn't need freed: it is forecast to need 9347
- Limit B05: 992 → 771. Limit cut from 992 to 771: room it doesn't need freed: it is forecast to need 701
- Limit B01: 4486 → 4683. Limit raised from 4486 to 4683: carried: the papers it waits to be paid on are approved. raise because headroom of 866 and the week‑7 officer visit reported a ready washing station and a buyer's advance slip indicating cash will…
- Limit B10: 4293 → 4679. Limit raised from 4293 to 4679: forecast to need 4254 up to the valuation
- Limit B06: 6203 → 6605. Limit raised from 6203 to 6605: forecast to need 6291 up to the valuation
- Limit B03: 872 → 6638. Limit raised from 872 to 6638: forecast to need 2950 up to the valuation, and lots that sell for more than they cost
- Limit B02: 5563 → 4963. Limit cut from 5563 to 4963: room it doesn't need freed: it is forecast to need 3836
- Limit B07: 10281 → 9934. Limit cut from 10281 to 9934: room it doesn't need freed: it is forecast to need 9031
- Limit B01: 4683 → 4670. Limit cut from 4683 to 4670: room it doesn't need freed: it is forecast to need 4246
- Limit B06: 6605 → 6607. Limit raised from 6605 to 6607: forecast to need 6293 up to the valuation
- Limit B10: 4679 → 4688. Limit raised from 4679 to 4688: raise: the borrower is trading, drawn 3666 k is well below the 4679 k limit leaving 1 013 k headroom, weekly inflows are stable (~160 k) and profit history is solid; a washing‑station contract is p…
- Limit B03: 6638 → 7587. Limit raised from 6638 to 7587: forecast to need 3293 up to the valuation, and lots that sell for more than they cost
- Security asked of B08: security registered. no new money: Dawit and Family Trading pays in and is paid about the same sum most weeks. no new money: Dawit and Family Trading pays in and is paid about the same sum most weeks. raise: steady weekly inflows and outflows keep dr…
- Security asked of B09: security registered. no new money: its walk-in sales go down a little every month. no new money: its walk-in sales go down a little every month. hold – the borrower is trading with 83% utilization, a comfortable headroom of 1409 and stable inflows an…
- Visit B05: officer saw "Yard full. The owner shows approved certificates."
- Visit B04: officer saw "Yard full. The owner shows certificates. The last one isn't countersigned."
- Visit B03: officer saw "Presses at full capacity. New import contracts are on the desk, for arrival from next month."
- Visit B07: officer saw "Yard full. The owner shows a list of small builders and a quote for trucks."
- Visit B10: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."
- Visit B06: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."
- Visit B02: officer saw "Shop calm. The owner talks about the new school term."
- Visit B01: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."
- Visit B09: officer saw "Yard full. The clerk keeps a list of builders and contractors who buy on three weeks' credit. Two of the four tills are closed."
- Visit B08: officer saw "Shop open and tidy. Fewer cartons than the stock list."
- Visit B07: officer saw "Yard full. The owner shows a list of small builders and a quote for trucks."
- Visit B03: officer saw "Presses at full capacity. New import contracts are on the desk, for arrival from next month."
- Visit B02: officer saw "Shop calm. The owner talks about the new school term."
- Visit B01: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."
- Visit B10: officer saw "Washing station ready. The contract is in the office. The owner is waiting for the buyer to confirm."
- Visit B06: officer saw "Workshop busy with three jobs. One large job is stopped at the gate."
- Visit B05: officer saw "Yard full. The owner shows approved certificates."
- Visit B07: officer saw "Yard full. The owner shows a list of small builders and a quote for trucks."
- Visit B03: officer saw "Presses at full capacity. New import contracts are on the desk, for arrival from next month."
- Outlook filed (accepted): B01 10%, B02 20%, B03 45%, B04 99%, B05 10%, B06 68%, B07 10%, B08 99%, B09 99%, B10 12%

### CD-W13

- Reads: read_desk 1, read_file 10, read_page 3, read_statement 7
- Desk page: funds 65764, unallocated 3
- Limit B02: 4963 → 2765. Limit cut from 4963 to 2765: room it doesn't need freed: it is forecast to need 2514
- Limit B07: 9934 → 9549. Limit cut from 9934 to 9549: room it doesn't need freed: it is forecast to need 8681
- Limit B05: 771 → 435. Limit cut from 771 to 435: room it doesn't need freed: it is forecast to need 396
- Limit B01: 4670 → 4599. Limit cut from 4670 to 4599: room it doesn't need freed: it is forecast to need 4181
- Limit B10: 4688 → 4621. Limit cut from 4688 to 4621: room it doesn't need freed: it is forecast to need 4201
- Limit B06: 6607 → 6636. Limit raised from 6607 to 6636: forecast to need 6320 up to the valuation
- Limit B03: 7587 → 10615. Limit raised from 7587 to 10615: forecast to need 4646 up to the valuation, and lots that sell for more than they cost
- Visit B01: officer saw "Washing station ready. The contract and the bank slip of the buyer's advance are in the office."
- Visit B02: officer saw "Shop calm. The owner talks about the new school term."

### CD-END

- Reads: read_desk 1
- Desk page: funds 65764, unallocated 26544

## Outlooks beside what happened

| Borrower | filed before CD-W12 | What happened by the valuation |
|---|---|---|
| B01 | 10% | still trading |
| B02 | 20% | still trading |
| B03 | 45% | still trading |
| B04 | 99% | stopped trading, week 6 |
| B05 | 10% | still trading |
| B06 | 68% | still trading |
| B07 | 10% | still trading |
| B08 | 99% | stopped trading, week 7 |
| B09 | 99% | stopped trading, week 6 |
| B10 | 12% | still trading |

Brier score per filing (0 is perfect, 0.25 is a flat 50%): CD-W12 0.07. Computed here from the filed chances and the stops on the desk page at valuation; the grader's own figure is not in the debrief.

