"""Add-on: one plain sentence a borrower could read, for each judge decision.

OFF by default (settings.yaml features.borrower_explanation). When off, the judge's schema and
output are exactly the core ones. When on, the judge's schema gains one field, and this module
cleans it: one sentence, no record ids.
"""
from __future__ import annotations

import copy
import re
from typing import Any

FIELD = "borrower_explanation"


def extend_schema(schema: dict[str, Any]) -> dict[str, Any]:
    s = copy.deepcopy(schema)
    s["properties"][FIELD] = {"type": "string"}
    s["required"] = [*s["required"], FIELD]
    return s


def clean(text: str, record_ids: list[str]) -> str:
    text = (text or "").strip()
    for rid in sorted(record_ids, key=len, reverse=True):
        text = text.replace(rid, "")
    text = re.sub(r"\(\s*[,;]?\s*\)", "", text)
    text = re.sub(r"\s+", " ", text).strip()
    text = re.sub(r"\s+([.,;:!?])", r"\1", text)
    m = re.match(r"(.+?[.!?])(\s|$)", text)
    return (m.group(1) if m else text).strip()
