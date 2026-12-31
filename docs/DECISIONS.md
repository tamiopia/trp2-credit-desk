# Decisions

1. **One folder per part, one `node.py` each.** Parts meet only in `graph.py` through typed state.
   Reason: Week 3's architecture mark; keeps each part testable on its own.
2. **Same node shape everywhere**, `node(state, ctx) -> dict`, with services passed in `DeskContext`.
   Reason: tests can swap the model, store and tools without patching.
3. **Main model judges; a small model reads only visit notes**, fixed fields + record ids only.
   Reason: notes are subjective; everything else is plain records handled in code.
4. **Every judgment must cite record ids from its case**, or it is dropped.
5. **Human escalation right after the guard.** Anything needing a person waits; it is never scheduled.
6. **Idempotency keys in memory** so no action goes out twice after a restart (a Week 3 lesson).
7. **Memory through four verbs** (remember, recall, search, forget) over the LangGraph store.
8. **Langfuse for traces and cost**, free Hobby plan; off when no keys are set.
9. **Groq through the official `groq` SDK**, as in Week 3, with `provider:model` ids.
10. **Add-ons behind switches, off by default** (override log, borrower explanation), so the graded
    core path does not change.
11. **The Week 3 relay transport** (connect out, poll the endpoint inbox) for operator@1.0.0, because it
    passed Check contract and needs no public address.
12. **SQLite store per run** for the tick ledger, idempotency keys, visits and notes, so a restart
    neither repeats a week nor sends a move twice.
13. **Shapes, not names:** borrowers, limits, drawn amounts and weekly rows are found by the data's
    shape, and tool arguments by the run's tools/list schema (Week 2/3 lesson: guessed names failed).
14. **Code holds when the model can't judge:** no model, a failed call or an answer citing no record
    means the limit is held (never raised) and the outlook comes from the base rate.
15. **Officer visits at the end of a week, read next week:** a visit's result is judged with that
    week's records the following week.
