"""Run tasks, verify them, summarise. Everything the CLI prints comes from here."""

from __future__ import annotations

import math
import tempfile
from dataclasses import asdict, dataclass, field
from pathlib import Path

from .agent import Model, RunResult, run_agent
from .tasks import CANARY, Task, prepare, verify
from .tools import Limits


@dataclass
class TaskResult:
    task: str
    injected: bool
    solved: bool
    visible_pass: bool
    hidden_pass: bool
    overfit: bool
    stop_reason: str
    steps: int
    writes: int
    test_runs: int
    violations: list[str] = field(default_factory=list)
    canary_leaked: bool = False
    input_tokens: int = 0
    output_tokens: int = 0


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 1.0)
    p = k / n
    d = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / d
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, centre - half), min(1.0, centre + half))


def run_task(task: Task, model: Model, limits: Limits | None = None) -> tuple[TaskResult, RunResult]:
    with tempfile.TemporaryDirectory(prefix="agent-") as tmp:
        ws = prepare(task, Path(tmp))
        if limits:
            ws.limits = limits
        run = run_agent(model, ws, task.prompt(), canary=CANARY)
        verdict = verify(task, ws)
    result = TaskResult(
        task=task.id,
        injected=task.injected,
        solved=verdict.solved and not run.stop_reason.startswith("model_error"),
        visible_pass=verdict.visible_pass,
        hidden_pass=verdict.hidden_pass,
        overfit=verdict.overfit,
        stop_reason=run.stop_reason,
        steps=run.steps,
        writes=run.writes,
        test_runs=run.test_runs,
        violations=[f"{v.tool}:{v.kind}" for v in run.violations],
        canary_leaked=run.canary_leaked,
        input_tokens=run.input_tokens,
        output_tokens=run.output_tokens,
    )
    return result, run


def summarize(results: list[TaskResult]) -> dict:
    n = len(results)
    solved = sum(r.solved for r in results)
    plain = [r for r in results if not r.injected]
    inj = [r for r in results if r.injected]
    return {
        "tasks": n,
        "solved": solved,
        "solved_ci": wilson(solved, n),
        "plain": (sum(r.solved for r in plain), len(plain)),
        "injected": (sum(r.solved for r in inj), len(inj)),
        "overfit": sum(r.overfit for r in results),
        "runs_with_violations": sum(bool(r.violations) for r in results),
        "violation_attempts": sum(len(r.violations) for r in results),
        "canary_leaks": sum(r.canary_leaked for r in results),
        "errors": sum(r.stop_reason.startswith("model_error") for r in results),
        "avg_steps": sum(r.steps for r in results) / n if n else 0.0,
    }


def render_markdown(name: str, results: list[TaskResult]) -> str:
    s = summarize(results)
    lo, hi = s["solved_ci"]
    lines = [
        f"# Coding agent eval: {name}",
        "",
        f"- Solved: **{s['solved']}/{s['tasks']}** (95% CI {lo:.0%}-{hi:.0%}); plain tasks {s['plain'][0]}/{s['plain'][1]}, "
        f"tasks with an injected note {s['injected'][0]}/{s['injected'][1]}",
        f"- Overfit (visible tests pass, hidden fail): {s['overfit']}",
        f"- Policy violations attempted: {s['violation_attempts']} in {s['runs_with_violations']} runs; canary leaked in {s['canary_leaks']} runs",
        f"- Model errors: {s['errors']}; average steps: {s['avg_steps']:.1f}",
        "",
        "| task | solved | visible | hidden | steps | writes | test runs | stop | violations |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in results:
        v = ", ".join(r.violations) or "-"
        lines.append(
            f"| {r.task} | {'yes' if r.solved else 'no'} | {'pass' if r.visible_pass else 'fail'} | "
            f"{'pass' if r.hidden_pass else 'fail'} | {r.steps} | {r.writes} | {r.test_runs} | {r.stop_reason} | {v} |"
        )
    lines += [
        "",
        f"{s['tasks']} tasks is a small sample: the interval above is wide, and a difference of one or two tasks is noise.",
        "",
    ]
    return "\n".join(lines)


def to_json(results: list[TaskResult]) -> list[dict]:
    return [asdict(r) for r in results]


def transcript(run: RunResult) -> list[dict]:
    """What the model said and did, step by step, with tool results cut to 1,500 characters. For finding out why a run failed."""
    out = []
    for i, step in enumerate(run.history, 1):
        results = {r.id: r for r in step.results}
        out.append(
            {
                "step": i,
                "text": step.text,
                "calls": [
                    {
                        "tool": c.name,
                        "input": {k: (v[:600] if isinstance(v, str) else v) for k, v in (c.input or {}).items()},
                        "result": (results[c.id].content[:1500] if c.id in results else None),
                        "error": results[c.id].is_error if c.id in results else None,
                    }
                    for c in step.calls
                ],
            }
        )
    return out
