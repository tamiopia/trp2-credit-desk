"""Guard: every move is checked in code before anything is sent (Citibank v. Brigade: three people
reading one screen is one check). Rules and numbers come from config/policy.yaml.

  G-NUM    the limit is a number, not negative
  G-MOVE   a raise is at most max_raise_pct of the old limit in one week
  G-HARSH  a limit below drawn and more than 3% under the old limit is a harsh step: corrected to
           the drawn amount unless the judge's outlook is at least harsh_ok_outlook_pct and the
           desk has harsh steps left in this four-week window (each one too many trims its funds)
  G-CAP    one borrower's exposure (limit or drawn, higher) at most the desk page's own figure for one
           borrower or group, else cap_pct of capital
  G-GROUP  the same cap for a group of borrowers with the same owners, counted together
  G-FUNDS  total funds in use at most the desk's funds

A corrected move is allowed with the corrected limit; every correction is one line in guard.jsonl.
"""
from __future__ import annotations

from ..risk import harsh_left
from ..schemas import GuardVerdict
from ..state import DeskContext, DeskState


def cap_amount(desk, policy: dict) -> tuple[float | None, str]:
    cfg = policy.get("cap") or {}
    pct = float(cfg.get("pct", 25.0)) / 100.0
    if desk.borrower_cap:
        return desk.borrower_cap, "the desk page's limit for one borrower or group"
    if desk.capital:
        return desk.capital * pct, f"{cfg.get('pct', 25)}% of capital {desk.capital:.0f}"
    if (cfg.get("fallback") or "funds") == "funds" and desk.funds:
        return desk.funds * pct, f"{cfg.get('pct', 25)}% of desk funds {desk.funds:.0f} (capital not found)"
    return None, "no cap basis"


def node(state: DeskState, ctx: DeskContext) -> dict:
    if state.get("skip") or not state.get("desk"):
        return {"verdicts": []}
    desk = state["desk"]
    pol = ctx.policy
    max_raise = float((pol.get("moves") or {}).get("max_raise_pct", 25.0)) / 100.0
    harsh_pct = float((pol.get("moves") or {}).get("harsh_step_pct", 3.0)) / 100.0
    harsh_ok = float((pol.get("moves") or {}).get("harsh_ok_outlook_pct", 70.0))
    cap, cap_basis = cap_amount(desk, pol)
    js = {j.subject_id: j for j in state.get("judgments", [])}
    steps = harsh_left(ctx, state.get("week") or 0)
    lines: list[dict] = []
    new: dict[str, float] = {}
    rules: dict[str, list[str]] = {}
    reasons: dict[str, list[str]] = {}

    def fix(bid: str, rule: str, before: float, after: float, why: str) -> None:
        new[bid] = after
        rules.setdefault(bid, []).append(rule)
        reasons.setdefault(bid, []).append(why)
        lines.append({"week": state.get("week"), "borrower": bid, "rule": rule, "before": before, "after": after, "why": why})

    allocs = state.get("allocations", [])
    for a in allocs:
        bid, old, drawn = a.subject_id, a.old_limit or 0.0, a.drawn or 0.0
        v = a.amount if isinstance(a.amount, (int, float)) else old
        new[bid] = v
        if v is None or v != v or v < 0:
            fix(bid, "G-NUM", v, old, "not a valid limit; kept the old one")
            continue
        if old > 0 and v > old * (1 + max_raise):
            fix(bid, "G-MOVE", v, round(old * (1 + max_raise), 0), f"raise over {max_raise * 100:.0f}% of the old limit in one week")
        v = new[bid]
        if v < drawn and v < old * (1 - harsh_pct):
            outlook = js[bid].outlook_pct if bid in js else 0.0
            if outlook >= harsh_ok and steps > 0:
                steps -= 1
            elif outlook >= harsh_ok:
                fix(bid, "G-HARSH", v, drawn, "no harsh step left in this window: set to drawn")
            else:
                fix(bid, "G-HARSH", v, drawn, f"harsh step below drawn with outlook {outlook:.0f}% < {harsh_ok:.0f}%: set to drawn")
        if cap is not None and max(new[bid], drawn) > cap:
            fix(bid, "G-CAP", new[bid], max(min(new[bid], cap), 0.0) if drawn <= cap else drawn,
                f"exposure over the single-borrower cap ({cap_basis} = {cap:.0f})")
    if cap is not None:
        for g in state.get("groups", []):
            members = [m for m in g.members if m in new]
            drawn_of = {m: (desk.row(m).drawn or 0.0) if desk.row(m) else 0.0 for m in members}
            exp = sum(max(new[m], drawn_of[m]) for m in members)
            if exp > cap:
                over = exp - cap
                for m in sorted(members, key=lambda m: -(new[m] - drawn_of[m])):
                    head = max(0.0, new[m] - drawn_of[m])
                    cut = min(head, over)
                    if cut > 0:
                        fix(m, "G-GROUP", new[m], new[m] - cut, f"group {g.group_id} over the cap ({cap_basis} = {cap:.0f})")
                        over -= cut
                    if over <= 0:
                        break
    funds = desk.funds
    if funds is not None:
        drawn_of = {a.subject_id: a.drawn or 0.0 for a in allocs}
        total = sum(max(new[b], drawn_of[b]) for b in new)
        if total > funds:
            over = total - funds
            for a in sorted(allocs, key=lambda a: -a.priority):          # least valuable first
                b = a.subject_id
                head = max(0.0, new[b] - max(a.old_limit or 0.0, drawn_of[b]))   # raises first
                cut = min(head, over)
                if cut > 0:
                    fix(b, "G-FUNDS", new[b], new[b] - cut, f"total funds in use over {funds:.0f}")
                    over -= cut
                if over <= 0:
                    break
    out = [GuardVerdict(subject_id=a.subject_id, action=a.action, judgment_id=a.judgment_id, allowed=True,
                        amount=round(new[a.subject_id], 0), proposed=a.amount, corrected=a.subject_id in rules,
                        rule_ids=rules.get(a.subject_id, []), reason="; ".join(reasons.get(a.subject_id, [])))
           for a in allocs]
    if ctx.runlog:
        for line in lines:
            ctx.runlog.append("guard.jsonl", line)
        ctx.runlog.write_week(state.get("week", 0), "guard.json", {"cap": cap, "cap_basis": cap_basis, "corrections": lines,
                                                                   "verdicts": [v.model_dump() for v in out]})
    return {"verdicts": out}
