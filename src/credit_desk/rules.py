"""The run's own rules, read at run time from its handbook, tool descriptions and refusals.

Another run may use other numbers, so config/policy.yaml only holds the fallback for a rule that
isn't found. What was found, and where, is written to runs/<run_id>/rules.json.
"""
from __future__ import annotations

import re
from typing import Any

WORDS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen".split())}
ORDINALS = {w: i for i, w in enumerate("zeroth first second third fourth fifth sixth seventh eighth".split())}
N = r"(\d+|" + "|".join(WORDS) + r")"
TH = r"(\d+(?:st|nd|rd|th)|" + "|".join(ORDINALS) + r")"
PART = r"(half|third|quarter|fifth|sixth|seventh|eighth|ninth|tenth|twelfth)"
PARTS = {"half": 2, "third": 3, "quarter": 4, "fifth": 5, "sixth": 6, "seventh": 7, "eighth": 8, "ninth": 9, "tenth": 10, "twelfth": 12}
PCT = r"(\d+(?:\.\d+)?)\s*(?:%|per ?cent)"

# (part of the policy, its key, the wordings that state it, the least and most that make sense)
HANDBOOK: list[tuple[str, str, list[str], float, float]] = [
    ("moves", "harsh_max", [rf"each harsh step after the {TH}", rf"more than {N} harsh steps"], 0, 20),
    ("moves", "harsh_window_weeks", [rf"harsh step after the \S+ (?:with)?in (?:any )?{N} weeks",
                                     rf"harsh steps (?:with)?in (?:any )?{N} weeks"], 1, 52),
    ("moves", "harsh_step_pct", [rf"more than {PCT} (?:under|below) the old limit"], 0, 50),
    ("officer", "visits_per_week", [rf"visits?\W+{N} (?:a|per|each|every) week", rf"{N} visits? (?:a|per|each|every) week"], 0, 50),
    ("allocation", "stops_after_weeks_over", [rf"after {N} weeks (?:running |in a row |straight )?over (?:the|its) limit"], 1, 52),
    ("quarter", "weeks", [rf"sets? limits for {N} weeks"], 1, 60),
    ("quarter", "weeks_after", [rf"(?:another|further) {N} weeks[^.]*valued", rf"valued {N} weeks (?:later|after)"], 0, 60),
    ("quarter", "interest_week_pct", [rf"interest is {PCT} (?:a|per|each|every) week"], 0, 5),
]
# what security does, stated by the handbook and shown by the closed files: no fallback, so unknown stays unknown
SECURITY_GAIN = [rf"registered[^.]*?(?:raises?|adds?|lifts?)[^.]*? {N} (?:percentage )?points?\b", rf"registered[^.]*?(?:raises?|adds?|lifts?)[^.]*? {PCT}"]
SECURITY_LEAD = [rf"registered (?:at least |no later than |more than )?{N} weeks? (?:earlier|before|ahead)"]
SALES_FALL = rf"(?:sales|receipts|takings|turnover)[^.]*?(?:down|fell|fall|lower|dropped)[^.]*? (?:(?:an?|one) {PART}|{PCT})[^.]*? for {N} weeks"
SUPPLIERS_WAIT = [rf"suppliers? waiting[^.]{{0,20}} (?:an?|one) {PART} of", rf"suppliers? waiting[^.]{{0,20}} {PCT} of"]
OUTLOOK_WEEKS = r"(?:filed|file them|due)[^.]{0,40}weeks? ((?:\d+|,|and|\s)+)"


def number(word: str) -> float | None:
    w = word.lower()
    if w in WORDS or w in ORDINALS:
        return float(WORDS.get(w, ORDINALS.get(w, 0)))
    m = re.match(r"\d+(\.\d+)?", w)
    return float(m.group(0)) if m else None


def from_handbook(text: str) -> dict[tuple[str, str], Any]:
    """The rules a handbook states in so many words. One it doesn't state is left out."""
    t = re.sub(r"\s+", " ", (text or "").lower())
    found: dict[tuple[str, str], Any] = {}
    for part, key, wordings, least, most in HANDBOOK:
        for w in wordings:
            m = re.search(w, t)
            v = number(m.group(1)) if m else None
            if v is not None and least <= v <= most:
                found[(part, key)] = int(v) if v == int(v) else v
                break
    for w in SUPPLIERS_WAIT:
        m = re.search(w, t)
        if m:
            found[("allocation", "suppliers_wait_pct")] = round(100 / PARTS[m.group(1)], 1) if m.group(1) in PARTS else float(m.group(1))
            break
    m = re.search(OUTLOOK_WEEKS, t)
    weeks = [int(x) for x in re.findall(r"\d+", m.group(1))] if m else []
    if weeks and all(1 <= w <= 60 for w in weeks):
        found[("outlook", "weeks")] = weeks
    return found


def about_security(handbook: str, closed_files: str) -> dict[str, float]:
    """What the run says of security: points it adds to the part recovered, how many weeks earlier it must be
    registered, and how far and how long sales fell in a closed file where it was. The worst such file counts."""
    t, found = re.sub(r"\s+", " ", (handbook or "").lower()), {}
    for key, wordings in (("gain_pct", SECURITY_GAIN), ("lead_weeks", SECURITY_LEAD)):
        m = next((m for w in wordings if (m := re.search(w, t))), None)
        if m and (v := number(m.group(1))) is not None and v <= 100:
            found[key] = v
    falls = []
    for entry in re.split(r"\n+|(?<=[.!?])\s+(?=\d+[.)] )", (closed_files or "").lower()):
        m = re.search(SALES_FALL, entry) if "registered" in entry else None
        if m:
            falls.append((round(100 / PARTS[m.group(1)], 1) if m.group(1) else float(m.group(2)), number(m.group(3)) or 0.0))
    if falls:
        found["sales_fall_pct"], found["sales_fall_weeks"] = max(falls, key=lambda f: f[0] * f[1])
    return found


def learn(ctx: Any, handbook: str, closed_files: str = "") -> dict[str, dict[str, Any]]:
    """Put the handbook's numbers over the fallbacks in this run's policy; says where each came from.
    Runs every week: a rule the page no longer states goes back to its fallback."""
    found = from_handbook(handbook)
    out: dict[str, dict[str, Any]] = {}
    keys = [(p, k) for p, k, *_ in HANDBOOK] + [("allocation", "suppliers_wait_pct"), ("outlook", "weeks")]
    config = ctx.extras.setdefault("rules_from_config", {(p, k): (ctx.policy.get(p) or {}).get(k) for p, k in keys})
    for part, key in keys:
        have = config[(part, key)]
        if (part, key) in found or have is not None:
            ctx.policy[part] = {**(ctx.policy.get(part) or {}), key: found.get((part, key), have)}
        out[f"{part}.{key}"] = {"value": found.get((part, key), have), "fallback": have,
                                "from": "handbook" if (part, key) in found else "config"}
    ctx.policy["security"] = about_security(handbook, closed_files)
    for key, page in (("gain_pct", "handbook"), ("lead_weeks", "handbook"), ("sales_fall_pct", "closed-files"), ("sales_fall_weeks", "closed-files")):
        v = ctx.policy["security"].get(key)
        out[f"security.{key}"] = {"value": v, "fallback": None, "from": page if v is not None else "not stated"}
    return out


def most_weeks(text: str) -> int | None:
    """The most weeks a text allows at a time: 'one_to_eight_weeks', 'at most 6 weeks', 'up to ten weeks'."""
    t = re.sub(r"[_\s]+", " ", (text or "").lower())
    for w in (rf"{N} (?:to|-|and|or) {N} weeks", rf"(?:at most|up to|maximum(?: of)?|max|no more than|limit(?: of| is)?) {N} weeks",
              rf"{N} weeks (?:at most|at a time|or fewer|or less|maximum|max)"):
        m = re.search(w, t)
        if m:
            return int(number(m.groups()[-1]) or 0) or None
    return None


def read_apart_from(text: str) -> int | None:
    """The week from which a tool reads on their own: 'weeks from 1 on are read on their own'."""
    m = re.search(r"weeks? from (-?\d+) (?:on|onwards?) (?:are|is) read (?:on their own|separately|apart)", re.sub(r"\s+", " ", (text or "").lower()))
    return int(m.group(1)) if m else None


def shorter(asked: int, refusal: str) -> int | None:
    """After a refusal for too long a span: how many weeks to ask for instead, if a shorter one could help."""
    t = refusal.lower()
    if asked <= 1 or not re.search(r"week|span|range|too (long|many)|window", t):
        return None
    said = most_weeks(refusal)
    return said if said and said < asked else max(1, asked // 2)
