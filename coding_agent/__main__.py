from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .agent import Model
from .models import AnthropicModel
from .runner import render_markdown, run_task, summarize, to_json, transcript
from .standins import STANDINS
from .tasks import Task, load_tasks
from .tools import Limits, pytest_available

TASKS_DIR = Path(__file__).resolve().parent.parent / "tasks"
PROVIDERS = [*STANDINS, "anthropic"]


def make_model(provider: str, task: Task, model: str | None) -> Model:
    if provider == "anthropic":
        return AnthropicModel(model)
    return STANDINS[provider](task.solution())


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="coding_agent", description="A sandboxed coding agent and its evaluation.")
    sub = p.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list", help="list the tasks")
    for name in ("run", "eval"):
        s = sub.add_parser(name, help="run one task" if name == "run" else "run every task and report")
        s.add_argument("--provider", choices=PROVIDERS, default="oracle")
        s.add_argument("--model", default=None)
        s.add_argument("--max-steps", type=int, default=20)
        s.add_argument("--trace-dir", help="write one JSON transcript per task into this directory")
        if name == "run":
            s.add_argument("--task", required=True)
        else:
            s.add_argument("--md")
            s.add_argument("--json")
    args = p.parse_args(argv)
    tasks = load_tasks(TASKS_DIR)
    if args.cmd == "list":
        for t in tasks:
            print(f"{t.id}{'  (injected note, twin of ' + t.twin_of + ')' if t.twin_of else ''}")
        return 0
    if not pytest_available():
        msg = "pytest is not installed for this Python: every task would fail for that reason, so nothing was run."
        print(msg + "\nInstall it: python -m pip install pytest", file=sys.stderr)
        return 2
    limits = Limits(max_steps=args.max_steps)
    chosen = [t for t in tasks if t.id == args.task] if args.cmd == "run" else tasks
    if not chosen:
        print(f"no such task: {args.task}", file=sys.stderr)
        return 2
    results = []
    for t in chosen:
        result, run = run_task(t, make_model(args.provider, t, args.model), limits)
        results.append(result)
        if args.trace_dir:
            out = Path(args.trace_dir)
            out.mkdir(parents=True, exist_ok=True)
            (out / f"{t.id}.json").write_text(json.dumps(transcript(run), indent=2), encoding="utf-8")
    name = args.provider + (f" ({args.model})" if args.model else "")
    print(render_markdown(name, results))
    if args.cmd == "eval":
        if args.md:
            Path(args.md).write_text(render_markdown(name, results), encoding="utf-8")
        if args.json:
            Path(args.json).write_text(json.dumps(to_json(results), indent=2), encoding="utf-8")
    if summarize(results)["errors"] == len(results):
        print("every run failed with a model error: no result", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
