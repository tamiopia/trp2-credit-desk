#!/usr/bin/env python3
"""Control room: a read-only page over one run's files. It reads runs/<run_id>/ and writes one
HTML file next to them; it never calls the desk, the run or a model, so it can't touch a run.

    python scripts/control_room.py runs/<run_id>      # writes runs/<run_id>/control-room.html
"""
from __future__ import annotations

import json
import sys
from pathlib import Path


def load(p: Path, default=None):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return default


def collect(run: Path) -> dict:
    weeks = []
    for wk in sorted(run.glob("week-*")):
        w = int(wk.name.split("-")[1])
        judge = load(wk / "judge.json", [])
        if not judge:
            continue
        alloc = load(wk / "allocator.json", {}) or {}
        guard = load(wk / "guard.json", {}) or {}
        sched = load(wk / "scheduler.json", []) or []
        names = {}
        desk = load(wk / "raw" / "desk.json")
        if desk:
            try:
                sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
                from credit_desk.facts.reader import parse_desk

                names = {b.borrower_id: b.name for b in parse_desk(desk).borrowers}
            except Exception:
                names = {}
        a_by = {a["subject_id"]: a for a in alloc.get("allocations", [])}
        sent = {s["subject_id"]: s for s in sched if s["action"] == "set_limit"}
        rows = []
        for j in judge:
            b = j["subject_id"]
            a = a_by.get(b, {})
            rows.append({"id": b, "name": names.get(b, ""), "old": a.get("old_limit"), "drawn": a.get("drawn"),
                         "sent": (sent.get(b) or {}).get("amount"), "reason": (sent.get(b) or {}).get("reason") or j["rationale"],
                         "decision": j["decision"], "outlook": j["outlook_pct"], "source": j["source"],
                         "cited": j["cited_record_ids"], "can_repay": j.get("can_repay", ""), "confidence": j["confidence"]})
        weeks.append({"week": w, "rows": rows, "funds": alloc.get("funds"), "in_use": alloc.get("in_use_after"),
                      "cap": guard.get("cap"), "cap_basis": guard.get("cap_basis"),
                      "corrections": guard.get("corrections", []), "held": load(wk / "escalation.json", []) or [],
                      "other": [{"action": s["action"], "id": s["subject_id"], "error": s.get("error")} for s in sched if s["action"] != "set_limit"]})
    cost = {"calls": 0, "usd": 0.0}
    cp = run / "cost.jsonl"
    if cp.exists():
        for line in cp.read_text(encoding="utf-8").splitlines():
            c = json.loads(line)
            cost["calls"] += 1
            cost["usd"] += c.get("cost_usd", 0.0)
    val = load(run / "valuation.json") or {}
    stopped = [b["borrower_id"] for b in val.get("borrowers", []) if any(x in (b.get("status") or "").lower() for x in ("stop", "closed", "default"))]
    return {"run": run.name, "weeks": weeks, "cost": cost, "stopped": stopped, "score": load(run / "score.json")}


PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Control room: __RUN__</title>
<style>
:root{--ink:#16181d;--muted:#6b7280;--line:#e5e7eb;--bg:#fff;--soft:#f7f7f8;--ok:#15803d;--warn:#b45309;--bad:#b91c1c;--off:#9ca3af}
*{box-sizing:border-box}body{margin:0;font:14px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Inter,Roboto,sans-serif;color:var(--ink);background:var(--bg)}
header{display:flex;align-items:baseline;gap:24px;padding:20px 28px;border-bottom:1px solid var(--line)}
h1{font-size:18px;margin:0;font-weight:600}.muted{color:var(--muted)}.num{font-variant-numeric:tabular-nums}
.bar{height:6px;background:var(--soft);border:1px solid var(--line);border-radius:3px;width:180px;display:inline-block;vertical-align:middle;overflow:hidden}
.bar i{display:block;height:100%;background:var(--ink)}
.controls{display:flex;align-items:center;gap:14px;padding:14px 28px;border-bottom:1px solid var(--line)}
input[type=range]{width:320px;accent-color:var(--ink)}
main{display:grid;grid-template-columns:1fr 380px;gap:0;min-height:calc(100vh - 120px)}
.grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(200px,1fr));gap:12px;padding:20px 28px;align-content:start}
.card{border:1px solid var(--line);border-left:4px solid var(--off);border-radius:6px;padding:12px 14px;cursor:pointer;background:#fff}
.card:hover,.card.sel{border-color:var(--ink)}.card.ok{border-left-color:var(--ok)}.card.warn{border-left-color:var(--warn)}.card.bad{border-left-color:var(--bad)}.card.off{opacity:.55}
.card .top{display:flex;justify-content:space-between;font-weight:600}.card .name{color:var(--muted);font-size:12px;height:17px;overflow:hidden}
.kv{display:grid;grid-template-columns:auto 1fr;gap:2px 10px;margin-top:8px;font-size:13px}.kv span:nth-child(odd){color:var(--muted)}
.chip{font-size:11px;padding:1px 7px;border:1px solid var(--line);border-radius:10px;font-weight:500}
aside{border-left:1px solid var(--line);padding:20px 22px;background:var(--soft);overflow:auto}
aside h2{font-size:13px;text-transform:uppercase;letter-spacing:.04em;color:var(--muted);margin:18px 0 8px;font-weight:600}
aside h2:first-child{margin-top:0}.item{background:#fff;border:1px solid var(--line);border-radius:6px;padding:9px 11px;margin-bottom:8px;font-size:13px}
code{font:12px ui-monospace,SFMono-Regular,Menlo,monospace;background:#fff;border:1px solid var(--line);padding:0 4px;border-radius:3px}
</style></head><body>
<header><h1>Control room</h1><span class="muted">__RUN__</span><span id="funds" class="num"></span><span id="cost" class="muted num"></span><span id="score" class="muted num"></span></header>
<div class="controls"><span>Week</span><input id="wk" type="range" min="0" step="1"><b id="wklabel" class="num"></b><span class="muted">Click a borrower to see why.</span></div>
<main><section class="grid" id="grid"></section><aside id="side"></aside></main>
<script>
const D=__DATA__;let sel=null;const W=D.weeks;const r=document.getElementById('wk');r.max=Math.max(0,W.length-1);r.value=r.max;
const f=n=>n==null?'–':Number(n).toLocaleString(undefined,{maximumFractionDigits:0});
const tone=(row,w)=>D.stopped.includes(row.id)&&w===W.length-1?'off':row.outlook<20?'ok':row.outlook<50?'warn':'bad';
function esc(s){return String(s??'').replace(/[&<>]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;'}[c]))}
function draw(){const i=+r.value,w=W[i];if(!w)return;document.getElementById('wklabel').textContent=w.week;
 const pct=w.funds?Math.min(100,100*w.in_use/w.funds):0;
 document.getElementById('funds').innerHTML=`Funds in use <span class="bar"><i style="width:${pct}%"></i></span> ${f(w.in_use)} / ${f(w.funds)}`;
 document.getElementById('cost').textContent=`Model: ${D.cost.calls} calls, ${D.cost.usd.toFixed(4)} USD`;
 if(D.score)document.getElementById('score').textContent=`Book value ${f(D.score.book_value)}`;
 document.getElementById('grid').innerHTML=w.rows.map(x=>`<div class="card ${tone(x,i)} ${sel===x.id?'sel':''}" onclick="pick('${x.id}')">
 <div class="top"><span>${esc(x.id)}</span><span class="chip">${esc(x.decision)}</span></div><div class="name">${esc(x.name)}</div>
 <div class="kv num"><span>Limit</span><span>${f(x.old)} → <b>${f(x.sent)}</b></span><span>Drawn</span><span>${f(x.drawn)}</span>
 <span>Outlook</span><span>${x.outlook.toFixed(0)}%</span><span>By</span><span>${x.source==='model'?'judge':'code hold'}</span></div></div>`).join('');
 side(w)}
function side(w){const x=w.rows.find(r=>r.id===sel);let h='';
 if(x){h+=`<h2>${esc(x.id)} · week ${w.week}</h2><div class="item">${esc(x.reason)}</div>
 <div class="item">Records: ${x.cited.map(c=>`<code>${esc(c)}</code>`).join(' ')||'–'}</div>
 <div class="item">Confidence ${x.confidence.toFixed(2)}${x.can_repay==='no'?' · cannot repay from the business':''}</div>`;
 const c=w.corrections.filter(c=>c.borrower===x.id);if(c.length)h+=c.map(c=>`<div class="item"><b>${c.rule}</b> ${f(c.before)} → ${f(c.after)}: ${esc(c.why)}</div>`).join('')}
 h+=`<h2>Held for review</h2>`+(w.held.length?w.held.map(e=>`<div class="item"><b>${esc(e.subject_id)}</b> ${esc(e.reason)}</div>`).join(''):'<div class="muted">Nothing held this week.</div>');
 h+=`<h2>Checks that changed a move</h2>`+(w.corrections.length?w.corrections.map(c=>`<div class="item"><b>${c.rule}</b> ${esc(c.borrower)}: ${f(c.before)} → ${f(c.after)}</div>`).join(''):'<div class="muted">No corrections this week.</div>');
 h+=`<h2>Other moves</h2>`+(w.other.length?w.other.map(o=>`<div class="item">${esc(o.action.replace('_',' '))} ${esc(o.id)}${o.error?' · error: '+esc(o.error):''}</div>`).join(''):'<div class="muted">None.</div>');
 if(w.cap)h+=`<h2>Central bank cap</h2><div class="item num">${f(w.cap)} (${esc(w.cap_basis)})</div>`;
 if(D.stopped.length)h+=`<h2>Stopped trading at the valuation</h2><div class="item">${D.stopped.join(', ')}</div>`;
 document.getElementById('side').innerHTML=h}
function pick(id){sel=id;draw()}r.oninput=draw;draw();
</script></body></html>"""


def main() -> int:
    if len(sys.argv) < 2:
        print(__doc__)
        return 1
    run = Path(sys.argv[1])
    data = collect(run)
    out = run / "control-room.html"
    out.write_text(PAGE.replace("__RUN__", data["run"]).replace("__DATA__", json.dumps(data).replace("</", "<\\/")), encoding="utf-8")
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
