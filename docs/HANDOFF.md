# Hand-off: running and improving the desk (for Claude Code on Tamagn's computer)

## 1. Set up (once)
```bash
git clone https://github.com/tamiopia/trp2-credit-desk && cd trp2-credit-desk
python -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install -e ".[dev]" && pytest                     # all green before anything else
cp .env.example .env                                  # he fills GROQ_API_KEY, SIMHOURS_RELAY_MCP_URL, SIMHOURS_RELAY_KEY
```
He types the secrets himself. Never print `.env`.

## 2. A practice run
0. `credit-desk preflight`: every line "ok" before spending a run (env vars, config, one tiny model
   call, the relay answers). It prints no secret.
1. Sim Hours → My agents → Endpoints: his Week 3 relay endpoint "market" (operator 1.0.0) is active
   and can start the Credit Desk practice (credit-desk-practice v1.1.0; on Dec 31 Sim Hours listed
   20 practice attempts plus a 3-attempt practice assignment, best run counts). Reuse it: its relay
   key is the one from Week 3. Run ONE desk per relay, so stop the Week 3 agent first.
2. Start the desk and keep it running: `credit-desk run | tee agent.log` (PowerShell: `| Tee-Object agent.log`).
3. Check health and Check contract on the endpoint card. If Check contract fails, read the
   failing field in its report, fix `intake/frontdoor.py` only for that shape, test, retry.
4. Start a practice run (about 31 real minutes). Leave the process alone until the valuation tick.
5. Afterwards: `python scripts/run_summary.py runs/<run_id> > runs/<run_id>/SUMMARY.md`, add the
   run's link, the version (git commit) and its score to `runs/<run_id>/README.md`.
6. Read the debrief on the run page (and Export → ATIF if offered; then `scripts/atif_summary.py`).
   With the Sim Hours MCP connection (authoring endpoint), `my_agent_runs` and `run_debrief` read
   the same for his own ended runs.

## Run-day checklist (practice, then the two graded runs)
Deadlines (brief): final runs and repo due Sat Jan 2, 11 PM Addis; start the second graded run
by 9:45 PM Addis; interviews by Sun Jan 3, 6 AM Addis. A graded run takes about 62 minutes.

Before each run
- [ ] `git pull` and `pip install -e ".[dev]"`; `pytest` all green.
- [ ] Stop any other agent polling the same relay (the Week 3 agent): one desk per relay.
- [ ] `credit-desk preflight`: every line ok.
- [ ] `credit-desk run | tee agent.log` (PowerShell: `| Tee-Object agent.log`), left running.
- [ ] Endpoint card: Check health, Check contract pass. Then start "The Credit Desk (practice run)".

During the run
- [ ] agent.log shows `deliver -> {"event_id": ..., "status": "handled" ...}` each week.
- [ ] No `401` (stop, start a new run), no repeated tool errors in `runs/<id>/steps.jsonl`.

After the run
- [ ] `credit-desk check-tools runs/<id>` (first run especially), `python scripts/run_summary.py runs/<id> > runs/<id>/SUMMARY.md`.
- [ ] `python scripts/control_room.py runs/<id>` for the picture.
- [ ] Debrief from the run page; write `runs/<id>/README.md`: run link, git commit, score, the decision that cost most.
- [ ] One change at a time, tests green, bench before/after, a row in RESULTS.md.

Known grader pitfalls (staff answers in #all-tenx-support, Dec 25 and 26, Week 3)
- A deliver reply with a decimal number in it (e.g. a cost of 0.0) was saved as empty, so every
  case scored wrong_outcome. The desk's replies carry no numbers with decimals; a test checks this.
- `status` must be handled, accepted, deferred or ignored, and the reply must carry the event_id sent.
- A case is judged on the deliver reply and the world after the run together.
- `wrong_outcome` on every case doesn't mean the reply is badly formed. The grader compares the value of the
  loan book with what a careful desk would make of the same borrowers, "not the text of your reply" (lead tutor,
  #all-tenx-support, Jan 1). Weeks are linked, and the costly thing is a borrower that stops trading.

Repository visibility (lead tutor, #all-tenx-support, Dec 31): keep it public when you submit, so
the grader can open it; it may be private until then. The rule is about not handing your policy
or graded runs to other trainees.

## After practice run 01a2d239 (Jan 1, score 0): what changed
The fixes are in RESULTS.md, one row each. Look at these in the next run, they haven't met a real run yet:
- `rules.json`: each rule says `handbook`, `tool` or `refusal`. `config` means the wording wasn't recognised.
- The week's summary in the log counts refused reads as errors now.
- Before and after a change: `python -m replay.scenarios --label <change>` (made-up books, one per kind of failure).

## After practice run 01a2d2a4 (Jan 1, score 0): what changed
Statements came back but weren't understood, week 1 was refused, the desk was over its funds from week 5 to 13, and
three borrowers stopped. Four fixes followed (last four rows of RESULTS.md). In the next run, check:
- `week-01/facts.json`: `weeks_seen` is over 0 and `need_path` is filled for each borrower still trading. A
  statement row is one text, `week|in or out|other party|amount`.
- Week 1 answers `handled`. If the books open late, the log shows the wait.
- Week 1 makes more calls than before, to read last year's weeks: look at how long `deliver` takes (limit 120 s).
- `week-NN/allocator.json`: `in_use_after` is no more than `funds`, and `need` beside what was really drawn later.
- From week 10: sound borrowers' limits move towards their need up to the valuation.
- `rules.json`: the `quarter.*` rules say `handbook`.

## 3. Checks for the FIRST practice run (the real data shapes are not known yet)
Start with `credit-desk check-tools runs/<id>`: it lists the run's tools beside what the desk sends
and flags any required field the desk can't fill. Then the code reads records by shape and fills
tool arguments from tools/list, but check each:
- `runs/<id>/tools-list.json`: the nine `credit_*` tools are there. Compare each tool's input
  schema with `tools/node.py SYNONYMS` (borrower, limit, reason, page, chances). If credit_file_outlook
  takes another shape, fix `shape_value`, add a test in `tests/tools`, rerun.
- `runs/<id>/steps.jsonl`: every `"node": "tool"` line with `"ok": false` is a mismatch to fix.
- `runs/<id>/week-01/raw/desk.json` vs `week-01/facts.json`: borrowers, limits, drawn and funds
  were all found. If capital is not in the desk or the handbook, the cap falls back to 25% of funds
  (`guard.json` says which): check the handbook for the bank's capital and set it right.
- `week-01/raw/pages.json`: read the handbook and closed files; compare with `config/policy.yaml`
  (harsh step 3%, cap 25%, base rate 15%). Change config, not prompts.
- `week-01/raw/records.json`: statement rows were found (`facts.json` signals have weeks_seen > 0).
- Ticks: `steps.jsonl` intake lines show each week once; `"duplicate": true` only on repeats.
- Final tick: `valuation.json` exists. If not, the valuation tick's kind wasn't recognised:
  fix `FINAL_WORDS` in `intake/frontdoor.py`.

## 4. The improve loop
1. Pick the decision that cost the most (from the debrief and SUMMARY.md), name it in RESULTS.md.
2. Make one general change (a rule in config, a signal, the prompt's method), never a borrower-
   or world-specific rule.
3. `pytest` green; `python -m replay.bench --seeds 1 2 3 --label <change>` before and after.
4. Next practice run; compare SUMMARY.md and the debrief with the run before.
5. Keep the change only if it helped on more than one quarter; write what held for one quarter
   and what carries over.

## 5. What is still open
- No run has scored above 0 yet (4 practice runs on Jan 1). The last four fixes are tested on made-up books and
  saved answers only. Don't use a graded attempt until a practice run scores above 0.
- `CREDIT_POLICY.md` is a draft of what the code does: Tamagn writes the final one himself.
- `RESULTS.md` and `runs/` fill in from real runs.
- Langfuse: set the keys to see traces; `cost.jsonl` works without them.
- The control-room view: `python scripts/control_room.py runs/<run_id>` after each run.

## 6. Lessons already applied
See the table in `docs/PLAN.md`. The ones to watch in real runs: deliver answered fast
(Week 2), cost in one gateway (Week 3 cost 0/5), no action after a held move (MW-17), no
duplicate after a retry (MW-18) or a restart, caps in code (MW-09), names discovered not guessed.
