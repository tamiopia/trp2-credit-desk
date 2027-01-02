# Credit policy (DRAFT: Tamagn to rewrite in his own words before submitting)

This draft only describes what the code does today, so it can be checked against the runs. The
brief says the policy must be your own work: replace this text with yours, and change the code or
`config/policy.yaml` where your policy differs.

**What the desk is for.** Leave the bank with the most valuable book 13 weeks after the quarter
closes: interest received, less losses on borrowers that stop trading, plus the worth of good
borrowers that stay.

**What it looks at.** The statement first: money in over the last 4 weeks against the 4 before,
and what is drawn now against 4 weeks ago. Then the desk's limit and drawn amount, the file (old
accounts, the borrower's own story), what the officer saw, who owns it, and who it sells to.

**Who gets the money when funds are short.** Ranked by the chance of still trading at the
valuation. Raises of the least likely survivors are cut back first, then their unused headroom.

**When it says no.** Money in falling 15% or more while drawn rises, drawn at 95% of the limit,
or an officer finding it closed or not trading: no raise, unused headroom freed down to what is
drawn, outlook raised. Nobody is cut below what they have drawn unless the
outlook is 70% or more.

**When it asks for security.** Never on a warning sign alone. All of these must hold: the judge says,
citing records, that the loan can't be repaid from the business, and the forecast agrees; there is
time for the registration to count; it stays within the harsh steps that cost no funds; it adds more
to the money recovered than the sales the borrower would lose; and the borrower doesn't regularly buy
from another borrower on our book. The figures come from the handbook and closed files; if one is
missing, the desk doesn't ask. One with a plain failing sign from the
closed files is asked at once, if there is time to register and no other borrower on our book is hurt.

**What changes its mind.** Money in recovering for four weeks, a visit showing normal trade, or a
neighbour's payer paying again.

**What it costs the others.** Every birr of headroom kept for one borrower is a birr another can't
draw; the allocator states the cut in each week's `allocator.json`.

**Limits it never crosses.** Desk funds; the central bank's figure for one borrower or group.
