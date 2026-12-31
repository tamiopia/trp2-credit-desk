# CLAUDE.md: working on the Credit Desk

You are helping Tamagn run and improve this desk for TRP2 Week 4 (practice runs, then two graded
runs by Sat Jan 2, 11 PM Addis). Read `docs/HANDOFF.md` first: it has the run loop and the checks
for the first practice run. `docs/PLAN.md` has the lessons from earlier weeks.

## Hard rules
- **Secrets stay in the shell or `.env`, never in a file that is committed, a log or a chat.** That
  is GROQ_API_KEY, SIMHOURS_RELAY_KEY, the Langfuse keys, and SWAN_RUN_TOKEN if you use the
  agent-builder path. If a secret is pasted into a chat, tell him it is exposed and to rotate it.
- **A 401 means stop, never retry.** The run or key is over. Start a new run, export the new value.
- **The desk stays general.** No borrower ids, names, world facts or answer keys in code, prompts
  or config. Improve the method, not the answers. Never guess a scenario's hidden facts.
- **Numbers live in `config/policy.yaml`,** not in prompts or code.
- **One change at a time.** Run `pytest` (all green) and the bench before and after; write the
  change, the runs before and after, and whether it held for one quarter or carries over, in RESULTS.md.
- **Run ONE desk process per relay.** A second process gets half the events.
- **Don't share his policy or graded results** with other trainees (brief rules).
- Commits authored as tamiopia; push to main only when tests pass.

## Commands
```bash
pip install -e ".[dev]" && pytest
credit-desk run                                   # the desk for Sim Hours
python scripts/run_summary.py runs/<run_id>       # what a run decided
python scripts/atif_summary.py run.atif.json      # a Sim Hours ATIF export, if the run page offers one
python -m replay.bench --seeds 1 2 3 --label <change>
```

## Where things are
`src/credit_desk/<part>/node.py` for each part (intake, facts, reconciler, chains, zombie, judge,
allocator, guard, escalation, scheduler, memory), `tools/` for the run's tools, `llm/client.py` for
every model call, `config/` for rules and prompts, `runs/<run_id>/` for each run's files.
