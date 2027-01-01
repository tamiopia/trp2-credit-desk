"""Add-on: the trace reviewer. Run by hand after a run, never by the desk.

OFF by default (settings.yaml features.trace_reviewer). When on:
- the tracer also marks each week's trace with the run id, the week and the failures (runner.py);
- `credit-desk review runs/<id>` reads those traces from Langfuse (the run folder's steps.jsonl when
  the Langfuse keys aren't set), counts the failures in code, and asks the model to draft ONE fix;
- `credit-desk review runs/<id> --approve "<name>"` records who approved it and runs the replay bench
  with the fix; it passes only if the mean book value doesn't fall.
It writes review.json and REVIEW.md in the run folder and nothing else of the desk's: a passed fix is
still put in by a person. A number in policy.yaml is tried in a temporary copy of config/; any other
fix is made by a person first, and the bench then runs on their edited code.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from ..settings import CONFIG_DIR, ROOT, feature, load_policy, load_prompt, load_settings
from ..tracing.runlog import failures

SCHEMA = {
    "type": "object", "additionalProperties": False,
    "required": ["failure", "cause", "change", "where", "setting", "value", "how_to_check"],
    "properties": {
        "failure": {"type": "integer"}, "cause": {"type": "string"}, "change": {"type": "string"},
        "where": {"type": "string"}, "setting": {"type": ["string", "null"]},
        "value": {"type": ["number", "null"]}, "how_to_check": {"type": "string"}}}


# ------------------------------------------------------------------ reading
def from_files(run: Path) -> tuple[set[int], list[dict]]:
    """Weeks finished, and every failure with its week, from steps.jsonl."""
    week, done, found = None, set(), []
    path = run / "steps.jsonl"
    for line in path.read_text(encoding="utf-8").splitlines() if path.exists() else []:
        step = json.loads(line)
        if step["node"] == "intake" and not step.get("final"):
            week = step.get("week")
        if step["node"] == "tick_done" and week is not None:
            done.add(week)
        found += [{"week": week, "part": p, "error": e} for p, e in failures(step)]
    return done, found


def from_langfuse(run: Path, api: Any) -> tuple[set[int], list[dict]]:
    """The same from Langfuse's v2 observations: one trace a week, its root span named "week N"."""
    first = (run / "steps.jsonl").read_text(encoding="utf-8").split("\n", 1)[0]
    since = datetime.fromtimestamp(json.loads(first)["t"] - 3600, timezone.utc)
    where = json.dumps([
        {"type": "string", "column": "sessionId", "operator": "=", "value": run.name},
        {"type": "datetime", "column": "startTime", "operator": ">=", "value": since.isoformat()}])
    rows, cursor = [], None
    while True:
        page = api.observations_v_2.get_many(fields="core,basic", filter=where, limit=1000, cursor=cursor)
        rows += page.data
        cursor = page.meta.cursor
        if not cursor:
            break
    weeks = {r["traceId"]: int(m.group(1)) for r in rows if (m := re.fullmatch(r"week (\d+)", r.get("name") or ""))}
    found = [{"week": weeks.get(r["traceId"]), "part": r["name"], "error": r["statusMessage"]}
             for r in reversed(rows) if r.get("level") == "ERROR" and r.get("statusMessage")]
    return set(weeks.values()), found


def read_run(run: Path, settings: dict, api: Any = None) -> tuple[str, set[int], list[dict]]:
    if api is None:
        from ..tracing import Tracer

        api = Tracer(settings).api
    if api is None:
        return "run files (Langfuse keys not set)", *from_files(run)
    weeks, found = from_langfuse(run, api)
    if not weeks and not found:             # sent before the switch was on, or not ingested yet
        return "run files (Langfuse has no traces for this run)", *from_files(run)
    return "Langfuse", weeks, found


# ------------------------------------------------------------------ flagging
def group(weeks: set[int], found: list[dict], cfg: dict) -> list[dict]:
    """One row per kind of failure, most frequent first. Ids and figures are masked, so the same error for
    several borrowers is one row and no borrower id reaches the model or the suggested fix."""
    rows: dict[tuple[str, str], dict] = {}
    for f in found:
        text = re.sub(r"[\w.-]*\d[\w.-]*", "#", f["error"])[:300]
        r = rows.setdefault((f["part"], text), {"part": f["part"], "error": text, "count": 0, "weeks": []})
        r["count"] += 1
        if f["week"] is not None and f["week"] not in r["weeks"]:
            r["weeks"].append(f["week"])
    out = sorted(rows.values(), key=lambda r: -r["count"])
    missing = [w for w in range(1, int(cfg.get("weeks", 13)) + 1) if w not in weeks]
    if missing:                             # worse than any error: nothing was decided in those weeks
        out.insert(0, {"part": "desk", "error": "the week was never finished", "count": len(missing), "weeks": missing})
    return out[: int(cfg.get("max_failures", 8))]


# ------------------------------------------------------------------ drafting
def numbers(policy: dict, prefix: str = "") -> dict[str, float]:
    out: dict[str, float] = {}
    for k, v in policy.items():
        if isinstance(v, dict):
            out.update(numbers(v, f"{prefix}{k}."))
        elif isinstance(v, (int, float)) and not isinstance(v, bool):
            out[f"{prefix}{k}"] = v
    return out


def required_fields(run: Path, flags: list[dict]) -> dict[str, list[str]]:
    """What the failed tools ask for, from the run's own tools/list, to set beside what was sent."""
    path = run / "tools-list.json"
    tools = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    return {f["part"]: tools[f["part"]].get("required", []) for f in flags if f["part"] in tools}


def draft(run: Path, flags: list[dict], settings: dict, llm: Any) -> dict:
    allowed = numbers(load_policy())
    parts = sorted(p.parent.name for p in (ROOT / "src" / "credit_desk").glob("*/__init__.py"))
    res = llm.complete_json(settings["models"]["reviewer"], load_prompt("reviewer"),
                            {"failures": [{"number": i + 1, **f} for i, f in enumerate(flags)],
                             "fields_each_tool_requires": required_fields(run, flags), "policy_numbers": allowed, "parts_of_the_desk": parts}, SCHEMA, name="fix")
    fix = {k: res.data.get(k) for k in SCHEMA["required"]}
    if fix["setting"] not in allowed or not isinstance(fix["value"], (int, float)):
        fix["setting"] = fix["value"] = None        # only a number that exists in policy.yaml can be tried for them
    return {**fix, "model": res.model, "cost_usd": res.cost_usd}


# ------------------------------------------------------------------ the bench
def bench(label: str, seeds: list[int], config_dir: Path | None = None) -> float:
    """Mean book value of the desk as it stands, or with another config folder. No model: free and repeatable."""
    env = {**os.environ, **({"CREDIT_DESK_CONFIG": str(config_dir)} if config_dir else {})}
    r = subprocess.run([sys.executable, "-m", "replay.bench", "--no-model", "--label", label, "--seeds", *map(str, seeds)],
                       cwd=ROOT, env=env, capture_output=True, text=True, encoding="utf-8")
    if r.returncode:
        raise RuntimeError(f"the bench failed: {r.stderr[-400:]}")
    return json.loads(r.stdout.splitlines()[-1])["mean_desk"]


def config_with(setting: str, value: float, into: Path) -> Path:
    """A copy of config/ with one number of policy.yaml changed. The real config is not touched."""
    out = Path(shutil.copytree(CONFIG_DIR, into / "config"))
    policy = load_policy()
    *path, last = setting.split(".")
    at = policy
    for k in path:
        at = at[k]
    at[last] = type(at[last])(value)
    (out / "policy.yaml").write_text(yaml.safe_dump(policy), encoding="utf-8")
    return out


# ------------------------------------------------------------------ the two commands
def review(run: Path, settings: dict, llm: Any, api: Any = None, run_bench=bench) -> dict:
    cfg = settings.get("reviewer") or {}
    source, weeks, found = read_run(run, settings, api)
    flags = group(weeks, found, cfg)
    r = {"run": run.name, "source": source, "weeks_finished": sorted(weeks), "failures": flags, "fix": None,
         "status": "nothing to fix"}
    if flags and not found:                 # a guess here would look like an answer
        r["status"] = "no fix drafted: weeks are missing but no error was traced, so the cause is outside the traces. Look at the desk's own log"
    elif flags:
        try:
            r["fix"] = draft(run, flags, settings, llm)
            r["bench_before"] = run_bench(f"review-{run.name[:13]}-before", cfg.get("seeds", [1, 2, 3]))
            r["status"] = "waiting for approval"
        except Exception as e:              # the failures are still worth having without a draft
            r["status"] = f"no fix drafted: {str(e)[:200]}"
    return save(run, r)


def approve(run: Path, who: str, settings: dict, run_bench=bench) -> dict:
    r = json.loads((run / "review.json").read_text(encoding="utf-8"))
    if r["status"] != "waiting for approval":
        raise ValueError(f"nothing waits for approval here (status: {r['status']})")
    if not who.strip():
        raise ValueError("say who approves it")
    cfg, fix = settings.get("reviewer") or {}, r["fix"]
    label, seeds = f"review-{run.name[:13]}-after", cfg.get("seeds", [1, 2, 3])
    with tempfile.TemporaryDirectory() as tmp:
        conf = config_with(fix["setting"], fix["value"], Path(tmp)) if fix["setting"] else None
        r["bench_after"] = run_bench(label, seeds, conf)
    r["approved_by"], r["approved_at"] = who.strip(), time.strftime("%Y-%m-%d %H:%M")
    ok = r["bench_after"] >= r["bench_before"] - float(cfg.get("max_drop", 0))
    r["status"] = "approved, bench passed: a person may put it in" if ok else "approved, but the bench got worse: don't use it"
    return save(run, r)


def save(run: Path, r: dict) -> dict:
    (run / "review.json").write_text(json.dumps(r, indent=1, ensure_ascii=False), encoding="utf-8")
    (run / "REVIEW.md").write_text(as_text(r), encoding="utf-8")
    return r


def as_text(r: dict) -> str:
    out = [f"# Review of run {r['run']}", "", f"Read from: {r['source']}. Weeks finished: {len(r['weeks_finished'])}.",
           f"Status: **{r['status']}**", "", "## Failures"]
    out += [f"{i}. {f['part']}, {f['count']} times, weeks {', '.join(map(str, f['weeks'])) or 'unknown'}: {f['error']}"
            for i, f in enumerate(r["failures"], 1)] or ["None found."]
    if fix := r["fix"]:
        out += ["", "## Suggested fix (a draft by a model: check it before you approve)",
                f"- For failure: {fix['failure']}", f"- Likely cause: {fix['cause']}", f"- Change: {fix['change']}",
                f"- Where: {fix['where']}", f"- How to check: {fix['how_to_check']}"]
        out.append(f"- The bench will try: {fix['setting']} = {fix['value']}" if fix["setting"] else
                   "- The bench can't make this change itself: make it by hand, then approve, and it runs on your code.")
    if "bench_before" in r:
        out += ["", "## Replay bench (no model)", f"Mean book value before: {r['bench_before']}"
                + (f", with the fix: {r['bench_after']}. Approved by {r['approved_by']}, {r['approved_at']}." if "bench_after" in r else ""),
                "It doesn't exercise the model, the prompts or the relay: a fix there also needs a practice run."]
    return "\n".join(out) + "\n"


def main(run: str, approved_by: str | None = None) -> int:
    settings = load_settings()
    if not feature(settings, "trace_reviewer"):
        print("The trace reviewer is off. Set features.trace_reviewer: true in config/settings.yaml to use it.")
        return 1
    path = Path(run)
    if not (path / "steps.jsonl").exists():
        print(f"no steps.jsonl in {path}")
        return 1
    if approved_by is None:
        from ..llm import LLMClient

        r = review(path, settings, LLMClient(settings))
    else:
        try:
            r = approve(path, approved_by, settings)
        except (ValueError, OSError) as e:
            print(f"not approved: {e}")
            return 1
    print(as_text(r))
    return 0
