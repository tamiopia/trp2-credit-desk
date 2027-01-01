"""The read-only scripts work on a real run folder and change nothing in it."""
import subprocess
import sys
from pathlib import Path

from credit_desk.main import play_local

ROOT = Path(__file__).resolve().parents[1]


def test_run_summary_and_control_room_read_a_run(tmp_path):
    play_local(2, use_model=False, runs_dir=tmp_path, quiet=True)
    run = tmp_path / "local-seed2-nomodel"
    before = sorted(p.name for p in run.rglob("*"))
    s = subprocess.run([sys.executable, str(ROOT / "scripts/run_summary.py"), str(run)], capture_output=True, text=True, check=True)
    assert "## Week 13" in s.stdout and "Brier score" in s.stdout
    subprocess.run([sys.executable, str(ROOT / "scripts/control_room.py"), str(run)], capture_output=True, text=True, check=True)
    html = (run / "control-room.html").read_text(encoding="utf-8")
    assert "Control room" in html and '"week": 13' in html
    assert sorted(p.name for p in run.rglob("*")) == sorted(before + ["control-room.html"])


def test_check_tools_survives_odd_characters_through_a_windows_pipe(tmp_path):
    """A tool description or name outside cp1252 must neither fail to load nor fail to print."""
    import json
    import os

    f = tmp_path / "tools-list.json"
    f.write_text(json.dumps({"credit_\u2192_\u201dx\u201d": {}}, ensure_ascii=False), encoding="utf-8")
    env = {**os.environ, "PYTHONIOENCODING": "cp1252", "PYTHONUTF8": "0"}
    r = subprocess.run([sys.executable, "-m", "credit_desk.main", "check-tools", str(f)], capture_output=True, env=env)
    out = r.stdout.decode("utf-8")
    assert "Traceback" not in r.stderr.decode("utf-8", "replace")
    assert "\u2192" in out and "MISSING" in out


def test_token_counts_are_kept_and_secrets_are_not(tmp_path):
    import json

    from credit_desk.tracing import RunLog

    log = RunLog(tmp_path, "r")
    log.append("cost.jsonl", {"week": 1, "part": "judge", "model": "m", "tokens_in": 120, "tokens_out": 30, "cost_usd": 0.001,
                              "operator_token": "s3cret", "api_key": "k"})
    log.append("cost.jsonl", {"week": 1, "part": "judge", "model": "m", "tokens_in": "<redacted>", "tokens_out": "<redacted>", "cost_usd": 0.001})
    row = json.loads((log.dir / "cost.jsonl").read_text(encoding="utf-8").splitlines()[0])
    assert (row["tokens_in"], row["tokens_out"]) == (120, 30)
    assert row["operator_token"] == row["api_key"] == "<redacted>"
    s = subprocess.run([sys.executable, str(ROOT / "scripts/run_summary.py"), str(log.dir)], capture_output=True, text=True, check=True)
    assert "120 in / 30 out tokens" in s.stdout
