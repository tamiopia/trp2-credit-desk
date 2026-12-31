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
    html = (run / "control-room.html").read_text()
    assert "Control room" in html and '"week": 13' in html
    assert sorted(p.name for p in run.rglob("*")) == sorted(before + ["control-room.html"])
