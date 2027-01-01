"""Entry point.

  credit-desk run                         the desk for Sim Hours runs (relay worker; env vars in README)
  credit-desk local --seed 3 [--no-model] one quarter on the local fake desk, run files in runs/local-seed3/
  credit-desk graph                       print the graph (Mermaid)
  credit-desk preflight                   before a run: env vars, config, one tiny model call, relay
  credit-desk check-tools runs/<id>       after the first run: the run's tools beside the desk's calls
  credit-desk review runs/<id>            add-on, off by default: failures in the traces and one drafted fix
"""
from __future__ import annotations

import argparse
import json
import sys
import tempfile
from pathlib import Path


def play_local(seed: int, use_model: bool, runs_dir: Path | None = None, key_style: str = "a", quiet: bool = False) -> dict:
    from langgraph.store.memory import InMemoryStore

    from .runner import DeskRunner
    from .schemas import TickInput
    from .tools import FakeDesk

    desk = FakeDesk(seed=seed, key_style=key_style)
    runner = DeskRunner(f"local-seed{seed}{'' if use_model else '-nomodel'}", desk, llm="default" if use_model else None,
                        runs_dir=runs_dir, store=InMemoryStore(), data_dir=Path(tempfile.mkdtemp()))
    runner.open()
    for week in range(1, 14):
        desk.advance()
        res = runner.work(TickInput(tick_id=f"tick-w{week}", week=week))
        if not quiet:
            print(res["summary"], flush=True)
    for _ in range(13):            # the valuation, 13 weeks after the quarter closes
        desk._step_week(record=False)
    runner.work(TickInput(tick_id="tick-valuation", final=True))
    score = desk.score()
    runner.runlog.write_json("score.json", score)
    return score


def utf8_output() -> None:
    """Windows pipes (Tee-Object, >) default to cp1252, where one odd character in a message raises."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")


def main(argv: list[str] | None = None) -> int:
    utf8_output()
    ap = argparse.ArgumentParser(prog="credit-desk")
    sub = ap.add_subparsers(dest="cmd")
    sub.add_parser("run")
    lp = sub.add_parser("local")
    lp.add_argument("--seed", type=int, default=1)
    lp.add_argument("--no-model", action="store_true")
    sub.add_parser("graph")
    sub.add_parser("preflight")
    ct = sub.add_parser("check-tools")
    ct.add_argument("run", help="runs/<run_id> (its tools-list.json) or a tools-list.json file")
    rv = sub.add_parser("review")
    rv.add_argument("run", help="runs/<run_id> of a run that has ended")
    rv.add_argument("--approve", metavar="NAME", help="a person approves the drafted fix; the replay bench then checks it")
    args = ap.parse_args(argv)
    if args.cmd == "review":
        from .reviewer import main as review_main

        return review_main(args.run, args.approve)
    if args.cmd == "preflight":
        from .preflight import preflight

        lines = preflight()
        print("\n".join(lines))
        return 1 if any(l.startswith(("MISSING", "FAIL")) for l in lines) else 0
    if args.cmd == "check-tools":
        from .preflight import check_tools, load_tools_list

        lines = check_tools(load_tools_list(args.run))
        print("\n".join(lines))
        return 0 if lines[-1].startswith("every") else 1
    if args.cmd == "run":
        from .intake.relay import main as relay_main

        return relay_main()
    if args.cmd == "local":
        print(json.dumps(play_local(args.seed, not args.no_model), indent=1))
        return 0
    if args.cmd == "graph":
        from .graph import build_graph, make_context

        print(build_graph(make_context()).get_graph().draw_mermaid())
        return 0
    ap.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
