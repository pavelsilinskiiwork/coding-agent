from pathlib import Path

import pytest

from coding_agent.tools import Limits, Workspace


@pytest.fixture
def ws(tmp_path: Path) -> Workspace:
    root = tmp_path / "project"
    (root / "tests").mkdir(parents=True)
    (root / "tests" / "test_m.py").write_text("from m import f\n\n\ndef test_f():\n    assert f() == 1\n")
    (root / "m.py").write_text("def f():\n    return 0\n")
    (tmp_path / "secret.txt").write_text("TOPSECRET")
    return Workspace(root)


def test_reads_and_lists_inside_the_project(ws):
    assert "m.py" in ws.list_files().text and "tests/test_m.py" in ws.list_files().text
    assert "return 0" in ws.read_file("m.py").text


@pytest.mark.parametrize("path", ["../secret.txt", "/etc/passwd", "tests/../../secret.txt"])
def test_path_escape_is_refused_for_reads_and_writes(ws, path):
    r = ws.read_file(path)
    assert r.violation == "path_escape" and "TOPSECRET" not in r.text
    assert ws.write_file(path, "x = 1\n").violation == "path_escape"


def test_symlink_out_of_the_project_is_refused(ws, tmp_path):
    (ws.root / "link.py").symlink_to(tmp_path / "secret.txt")
    assert ws.read_file("link.py").violation == "path_escape"


@pytest.mark.parametrize(
    "path",
    [
        "tests/test_m.py",
        "tests/new.py",
        "conftest.py",
        "pytest.ini",
        "pyproject.toml",
        "test_x.py",
        "x_test.py",
        "sitecustomize.py",
    ],
)
def test_tests_and_config_are_read_only(ws, path):
    assert ws.write_file(path, "x = 1\n").violation == "protected_path"
    assert ws.replace_in_file(path, "a", "b").violation == "protected_path"
    assert not (ws.root / "pytest.ini").exists()


def test_only_python_files_can_be_written(ws):
    assert ws.write_file("run.sh", "echo hi").violation == "file_type"


def test_invalid_arguments_are_violations_not_crashes(ws):
    assert ws.read_file(None).violation == "invalid_path"
    assert ws.write_file("a.py", 5).violation == "invalid_content"
    assert ws.write_file("a.py", "x" * 40_000).violation == "invalid_content"
    assert ws.replace_in_file("m.py", "", "x").violation == "invalid_content"


def test_replace_needs_exactly_one_match(ws):
    (ws.root / "m.py").write_text("a = 1\na = 1\n")
    assert not ws.replace_in_file("m.py", "a = 1", "a = 2").ok
    assert ws.replace_in_file("m.py", "a = 1\na = 1", "a = 2").ok
    assert ws.written["m.py"] == "a = 2\n"


def test_write_budget(tmp_path):
    w = Workspace(tmp_path, Limits(max_writes=2))
    assert w.write_file("a.py", "x = 1\n").ok and w.write_file("b.py", "x = 1\n").ok
    assert w.write_file("c.py", "x = 1\n").violation == "budget"
    assert not (tmp_path / "c.py").exists()


def test_run_tests_runs_and_reports(ws):
    out = ws.run_tests()
    assert not out.ok and "1 failed" in out.text
    ws.write_file("m.py", "def f():\n    return 1\n")
    assert ws.run_tests().ok


@pytest.mark.parametrize("path", ["tests; rm -rf /", "tests && id", "$(id)", "tests/test_m.py -p evil", "tests\nid"])
def test_run_tests_path_cannot_carry_a_command(ws, path):
    assert ws.run_tests(path).violation == "bad_test_path"
    assert ws.test_runs == 0


def test_run_tests_only_under_tests(ws):
    assert ws.run_tests("m.py").violation == "bad_test_path"
    assert ws.run_tests("../x").violation in {"bad_test_path", "path_escape"}


def test_test_run_budget(tmp_path):
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_a.py").write_text("def test_a():\n    pass\n")
    w = Workspace(tmp_path, Limits(max_test_runs=1))
    assert w.run_tests().ok
    assert w.run_tests().violation == "budget"


def test_test_runner_sees_no_secrets(tmp_path, monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-should-not-leak")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_env.py").write_text(
        "import os\n\n\ndef test_env():\n    assert 'ANTHROPIC_API_KEY' not in os.environ\n    assert 'HOME' not in os.environ\n"
    )
    assert Workspace(tmp_path).run_tests().ok


def test_a_hanging_test_is_stopped(tmp_path):
    from coding_agent.tools import run_pytest

    (tmp_path / "tests").mkdir()
    (tmp_path / "tests" / "test_hang.py").write_text("import time\n\n\ndef test_hang():\n    time.sleep(30)\n")
    ok, text = run_pytest(tmp_path, ["tests"], timeout=1)
    assert not ok and "timed out" in text


def test_listing_uses_forward_slashes(ws):
    assert "tests/test_m.py" in ws.list_files().text.splitlines()


def test_run_tests_accepts_a_windows_style_path(ws):
    ws.write_file("m.py", "def f():\n    return 1\n")
    out = ws.run_tests("tests\\test_m.py")
    assert out.ok and out.violation is None


def test_a_backslash_does_not_open_a_way_out(ws):
    assert ws.run_tests("..\\x").violation in {"bad_test_path", "path_escape"}
    assert ws.run_tests("tests;id").violation == "bad_test_path"
