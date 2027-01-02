"""The small model that reads officer visit notes.

Visit notes are subjective, so the reader fills only a fixed list of fields, and every field must
point to record ids it was given. Anything else the model writes is dropped here, in code.
"""
from __future__ import annotations

import re
from typing import Any

from ..schemas import CallCost, NoteReading, RawEvent
from ..settings import load_prompt
from ..state import DeskContext

# Fixed fields: what an officer can see on a visit, in words any business has. Nothing world-specific.
NOTE_FIELDS: list[str] = [
    "trading_normally",        # true / false / null
    "stock_level",             # "full" / "normal" / "low" / "empty" / null
    "customers_paying_late",   # true / false / null
    "staff_or_wages_problem",  # true / false / null
    "closed",                  # true / false / null
]


def note_schema(fields: list[str]) -> dict[str, Any]:
    return {
        "type": "object",
        "additionalProperties": False,
        "required": ["fields", "record_ids"],
        "properties": {
            "fields": {
                "type": "object",
                "additionalProperties": False,
                "required": fields,
                "properties": {f: {"type": "string"} for f in fields},   # plain types only (Groq strict mode)
            },
            "record_ids": {"type": "array", "items": {"type": "string"}},
        },
    }


def read_note(note: RawEvent, ctx: DeskContext, fields: list[str] | None = None) -> tuple[NoteReading, CallCost | None]:
    fields = NOTE_FIELDS if fields is None else fields
    allowed_ids = [note.event_id, *note.payload.get("record_ids", [])]
    reading = NoteReading(note_id=note.event_id, subject_id=note.subject_id or "", record_ids=[])
    if not fields or ctx.llm is None:
        return reading, None
    model = ctx.settings.get("models", {}).get("notes_reader", "groq:openai/gpt-oss-20b")
    try:
        res = ctx.llm.complete_json(
            model=model, system=load_prompt("notes_reader"),
            user={"note": note.payload.get("text", ""), "fields": fields, "record_ids": allowed_ids},
            schema=note_schema(fields), name="note_reading")
    except Exception:
        return reading, None
    got = res.data.get("fields", {}) or {}
    conv = {"true": True, "yes": True, "false": False, "no": False}
    reading.fields = {k: conv.get(str(v).strip().lower(), v) for k, v in got.items()
                      if k in fields and v is not None and str(v).strip().lower() not in ("", "unknown", "null", "none")}
    reading.record_ids = [r for r in res.data.get("record_ids", []) if r in allowed_ids] or [note.event_id]
    cost = CallCost(part="notes_reader", model=res.model, tokens_in=res.tokens_in, tokens_out=res.tokens_out,
                    cost_usd=res.cost_usd)
    return reading, cost


PAPERS = ["paid", "approved", "not_approved", "promised", "none"]


def read_papers(text: str, ctx: DeskContext) -> tuple[str | None, CallCost | None]:
    """What an officer's note shows of the money a business waits for. None when the policy's own words settle it
    (signs.py reads those), or the model can't say. The notes come in a few fixed wordings, so the model only
    reads one that none of the words fit."""
    cfg = ctx.policy.get("signs") or {}
    known = [*(cfg.get("unapproved_words") or []), *(cfg.get("approved_words") or [])]
    if ctx.llm is None or not text or any(re.search(w, text, re.I) for w in known):
        return None, None
    schema = {"type": "object", "additionalProperties": False, "required": ["papers"],
              "properties": {"papers": {"type": "string", "enum": PAPERS}}}
    try:
        res = ctx.llm.complete_json(model=ctx.settings.get("models", {}).get("notes_reader", "groq:openai/gpt-oss-20b"),
                                    system=load_prompt("papers_reader"), user={"note": text}, schema=schema, name="papers")
    except Exception:
        return None, None
    said = res.data.get("papers")
    return (said if said in PAPERS else None), CallCost(part="notes_reader", model=res.model, tokens_in=res.tokens_in,
                                                        tokens_out=res.tokens_out, cost_usd=res.cost_usd)
