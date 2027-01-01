"""Chain engine and groups.

From each borrower's file it finds who owns it and who it sells to, and from its statement which other
borrowers it pays or is paid by. Two borrowers with an owner in
common, or the same group named in their files, are one group (the central bank's cap counts them
together). A borrower named as another's
customer is a trade link: if one can't pay, the other is hit (Kiyotaki and Moore). Outside payers
shared by several borrowers are links too. Field names are found by shape (owner/customer words).
"""
from __future__ import annotations

import re
from collections import defaultdict
from typing import Any

from ..schemas import ChainLink, Group
from ..state import DeskContext, DeskState

OWNER_WORDS = ("owner", "group", "shareholder", "director", "proprietor", "partner")
TRADE_WORDS = ("customer", "buyer", "payer", "client", "sells_to", "debtor", "supplier")


def _values(obj: Any, words: tuple[str, ...], depth: int = 0) -> list[str]:
    out: list[str] = []
    if depth > 4:
        return out
    if isinstance(obj, dict):
        for k, v in obj.items():
            kk = str(k).lower()
            if any(w in kk for w in words):
                if isinstance(v, str):
                    out += [x.strip() for x in re.split(r"[;,/]| and ", v) if x.strip()]
                elif isinstance(v, list):
                    out += [x if isinstance(x, str) else str(x.get("name", "")) for x in v if x]
                elif isinstance(v, dict) and v.get("name"):
                    out.append(str(v["name"]))
            else:
                out += _values(v, words, depth + 1)
    elif isinstance(obj, list):
        for x in obj:
            out += _values(x, words, depth + 1)
    return [o for o in out if o]


def node(state: DeskState, ctx: DeskContext) -> dict:
    if state.get("skip"):
        return {}
    desk = state.get("desk")
    names = {b.borrower_id: (b.name or "").lower() for b in (desk.borrowers if desk else [])}
    links: list[ChainLink] = []
    owners: dict[str, set[str]] = {}
    payers: dict[str, set[str]] = defaultdict(set)
    for bid, rec in (state.get("records") or {}).items():
        f = rec.get("file") or {}
        rid = f"file:{bid}"
        owners[bid] = {o.lower() for o in _values(f, OWNER_WORDS)}
        for t in _values(f, TRADE_WORDS):
            tl = t.lower()
            other = next((b for b, n in names.items() if b != bid and n and (n in tl or tl in n or b.lower() == tl)), None)
            if other:
                links.append(ChainLink(subject_id=bid, other=other, kind="trade", record_ids=[rid]))
            else:
                payers[tl].add(bid)
        since = (state.get("week") or 0) - 12               # last year's partners may be gone
        for line in ((rec.get("statement") or {}).get("weeks") or []) if isinstance(rec.get("statement"), dict) else []:
            for who in (line.get("who") or {}) if line["week"] >= since else {}:               # "in: a name" or "out: a name": another borrower paid, or was paid
                name = who.split(": ", 1)[-1].strip().lower()
                other = next((b for b, n in names.items() if b != bid and n and n == name), None)
                link = ChainLink(subject_id=bid, other=other, kind="trade", record_ids=[f"statement:{bid}:w{state.get('week', 0)}"]) if other else None
                if link and not any(l.subject_id == bid and l.other == other for l in links):
                    links.append(link)
    for payer, bs in payers.items():
        if len(bs) > 1:
            for b in sorted(bs):
                links.append(ChainLink(subject_id=b, other=payer, kind="payer", record_ids=[f"file:{x}" for x in sorted(bs)]))
    # groups: union borrowers that share an owner
    parent = {b: b for b in owners}

    def find(x: str) -> str:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    ids = sorted(owners)
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            if owners[a] & owners[b]:
                parent[find(a)] = find(b)
                links.append(ChainLink(subject_id=a, other=b, kind="owner", record_ids=[f"file:{a}", f"file:{b}"]))
    members = defaultdict(list)
    for b in ids:
        members[find(b)].append(b)
    groups = [Group(group_id="G-" + "-".join(sorted(m)), members=sorted(m), record_ids=[f"file:{x}" for x in sorted(m)])
              for m in members.values() if len(m) > 1]
    if ctx.runlog:
        ctx.runlog.write_week(state.get("week", 0), "chains.json",
                              {"links": [l.model_dump() for l in links], "groups": [g.model_dump() for g in groups]})
    return {"links": links, "groups": groups}
