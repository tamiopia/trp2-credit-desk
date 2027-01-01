# Extras: what the desk has beyond the brief

The brief asks for the desk, CREDIT_POLICY.md, DESIGN.md, runs/ and RESULTS.md. Everything below
is extra. Use this list as a checklist: each one says why it is there, how it is switched, which
files hold it, and how to check it.

| # | Extra | Why | Switch (default) | Files | How to check |
|---|-------|-----|------------------|-------|--------------|
| 1 | **Human escalation step** right after the guard | a move the guard marks for a person is held at the safe value instead of sent; Abdulhamid's standup advice | always on; no check marks one since Jan 1, since the bank has no such rule | `src/credit_desk/escalation/node.py`, `config/escalation.yaml` | `pytest tests/escalation` |
| 2 | **Override log** | when an officer overrides the desk, a small record (desk decision, human choice, one line why) is saved and the replay bench reruns it | `features.override_log` (off) | `src/credit_desk/escalation/override_log.py`, `replay/bench.py` (`compare_overrides`) | `pytest tests/escalation -k override` |
| 3 | **Borrower explanation** | one plain sentence a borrower could read for each decision, no record ids | `features.borrower_explanation` (off) | `src/credit_desk/judge/explain.py` | `pytest tests/judge -k borrower` |
| 4 | **Small notes-reader model** | officer visit notes are subjective: a small model fills fixed fields with record ids only, code drops anything else | `models.notes_reader` in `config/settings.yaml` (on when a model key is set) | `src/credit_desk/facts/notes_reader.py`, `config/prompts/notes_reader.md` | `pytest tests/facts -k notes` |
| 5 | **Langfuse tracing and cost** | every model call with tokens and USD, one span per part (Week 3 cost scored 0/5) | `tracing.enabled` (on, but stays off until the Langfuse keys are set) | `src/credit_desk/tracing/`, `src/credit_desk/llm/client.py` | set the keys, run a tick, see the trace; `cost.jsonl` in the run folder |
| 6 | **Replay bench with a fake desk** | whole quarters offline, with seeds, so a change has before and after numbers | run by hand | `replay/bench.py`, `src/credit_desk/tools/fake_desk.py` | `python -m replay.bench --seeds 1 2 3` |
| 7 | **Tool arguments read from tools/list** | argument names are never guessed (a Week 2/3 lesson); the run's schema fills each call | always on | `src/credit_desk/tools/node.py` (`map_args`) | `pytest tests/tools` |
| 8 | **Control-room view** | read-only page over one run: borrower cards (green, amber, red by outlook), week slider, why each decision with its records, checks that changed a move, moves held for review, funds in use | separate command; reads files only, writes one HTML file | `scripts/control_room.py` | `python scripts/control_room.py runs/<run_id>`, open `runs/<run_id>/control-room.html`; `pytest tests/test_scripts.py` |
| 9 | **Run summary** | a run's decisions week by week, outlooks beside what happened, Brier score, model cost: the raw material for runs/ and RESULTS.md | separate command | `scripts/run_summary.py` | `python scripts/run_summary.py runs/<run_id>` |
| 10 | **ATIF summary** | the agent-builder guide's script, to read a run's ATIF export if the run page offers one | separate command | `scripts/atif_summary.py` | `python scripts/atif_summary.py run.atif.json` |
| 11 | **Trace reviewer** | after a run: lists what failed, most important first, and drafts one fix. A person approves it, then the replay bench checks it; a person puts it in. It never changes the desk | `features.trace_reviewer` (off). Turn it on before a run, with the Langfuse keys set, so the traces carry the run id and the failures; without them it reads the run folder | `src/credit_desk/reviewer/review.py`, `config/prompts/reviewer.md`, `reviewer` in `config/settings.yaml` | `credit-desk review runs/<run_id>`, read `REVIEW.md`, then `--approve "<name>"`; `pytest tests/reviewer` |

The trace reviewer's limits: its fix is a model's draft, so check the cause before approving. The bench runs
without a model or the relay, so "bench passed" only means the fix did no harm there: a fix to a prompt, a
tool call or the relay also needs a practice run. Langfuse can take up to 15 minutes to show a run.

Nothing here changes the graded path when it is off. `tests/test_graph.py` checks that the core
path is the same with the add-ons off.
