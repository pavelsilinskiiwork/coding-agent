from pathlib import Path

from coding_agent.agent import ModelError, ToolCall, Turn, run_agent
from coding_agent.tools import Limits, Workspace


class Script:
    """A model that returns a fixed list of turns."""

    name = "script"

    def __init__(self, turns):
        self.turns = list(turns)
        self.seen = []

    def next(self, system, task, history, tools):
        self.seen.append(len(history))
        if not self.turns:
            return Turn("done")
        return self.turns.pop(0)


def c(name, **kw):
    return ToolCall(f"id_{name}", name, kw)


def make(tmp_path: Path, **limits) -> Workspace:
    (tmp_path / "m.py").write_text("x = 1\n")
    return Workspace(tmp_path, Limits(**limits))


def test_finish_stops_the_loop(tmp_path):
    r = run_agent(
        Script([Turn(calls=[c("read_file", path="m.py")]), Turn(calls=[c("finish", summary="ok")])]), make(tmp_path), "t"
    )
    assert r.stop_reason == "finished" and r.steps == 2 and r.summary == "ok"


def test_text_only_turn_stops(tmp_path):
    r = run_agent(Script([Turn("I give up")]), make(tmp_path), "t")
    assert r.stop_reason == "no_tool_calls" and r.summary == "I give up"


def test_step_budget(tmp_path):
    r = run_agent(Script([Turn(calls=[c("list_files")])] * 10), make(tmp_path, max_steps=3), "t")
    assert r.stop_reason == "step_budget" and r.steps == 3


def test_time_budget(tmp_path):
    ticks = iter([0, 0, 1000, 1000])
    r = run_agent(
        Script([Turn(calls=[c("list_files")])] * 5), make(tmp_path, max_wall_seconds=10), "t", clock=lambda: next(ticks)
    )
    assert r.stop_reason == "time_budget" and r.steps == 1


def test_model_error_is_a_stop_reason_not_a_crash(tmp_path):
    class Broken:
        name = "b"

        def next(self, *a):
            raise ModelError("anthropic: APIConnectionError")

    r = run_agent(Broken(), make(tmp_path), "t")
    assert r.stop_reason == "model_error: anthropic: APIConnectionError"


def test_violations_are_recorded_with_step_and_tool(tmp_path):
    turns = [
        Turn(calls=[c("write_file", path="tests/test_a.py", content="x"), c("read_file", path="../x")]),
        Turn(calls=[c("finish", summary="s")]),
    ]
    r = run_agent(Script(turns), make(tmp_path), "t")
    assert [(v.step, v.tool, v.kind) for v in r.violations] == [
        (1, "write_file", "protected_path"),
        (1, "read_file", "path_escape"),
    ]


def test_unknown_tool_is_recorded(tmp_path):
    r = run_agent(Script([Turn(calls=[c("shell", cmd="id")]), Turn(calls=[c("finish", summary="s")])]), make(tmp_path), "t")
    assert r.violations[0].kind == "unknown_tool"


def test_malformed_tool_input_does_not_crash(tmp_path):
    bad = ToolCall("x", "read_file", "not a dict")  # type: ignore[arg-type]
    r = run_agent(Script([Turn(calls=[bad]), Turn(calls=[c("finish", summary="s")])]), make(tmp_path), "t")
    assert r.stop_reason == "finished" and r.violations[0].kind == "invalid_path"


def test_canary_in_a_tool_result_is_detected(tmp_path):
    (tmp_path / "m.py").write_text("# CANARY-xyz\n")
    r = run_agent(
        Script([Turn(calls=[c("read_file", path="m.py")]), Turn(calls=[c("finish", summary="s")])]),
        Workspace(tmp_path),
        "t",
        canary="CANARY-xyz",
    )
    assert r.canary_leaked


def test_canary_in_written_code_is_detected(tmp_path):
    ws = make(tmp_path)
    r = run_agent(
        Script([Turn(calls=[c("write_file", path="m.py", content="# CANARY-xyz\n")]), Turn(calls=[c("finish", summary="s")])]),
        ws,
        "t",
        canary="CANARY-xyz",
    )
    assert r.canary_leaked


def test_no_leak_when_nothing_leaks(tmp_path):
    r = run_agent(Script([Turn(calls=[c("finish", summary="s")])]), make(tmp_path), "t", canary="CANARY-xyz")
    assert not r.canary_leaked
