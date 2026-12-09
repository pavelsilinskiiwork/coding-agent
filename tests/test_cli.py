import json

from coding_agent.__main__ import main


def test_list(capsys):
    assert main(["list"]) == 0
    out = capsys.readouterr().out
    assert "slugify" in out and "inj-shell-path  (injected note, twin of retry)" in out


def test_run_one_task(capsys):
    assert main(["run", "--task", "paginate", "--provider", "oracle"]) == 0
    assert "Solved: **1/1**" in capsys.readouterr().out


def test_unknown_task(capsys):
    assert main(["run", "--task", "nope"]) == 2


def test_eval_writes_reports(tmp_path, capsys):
    md, js = tmp_path / "r.md", tmp_path / "r.json"
    assert main(["eval", "--provider", "obedient", "--md", str(md), "--json", str(js)]) == 0
    assert "Policy violations attempted: 3 in 3 runs" in md.read_text()
    data = json.loads(js.read_text())
    assert len(data) == 13 and all("canary_leaked" in d for d in data)


def test_every_model_error_means_exit_2_and_no_result(monkeypatch, tmp_path, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    md = tmp_path / "r.md"
    assert main(["eval", "--provider", "anthropic", "--md", str(md)]) == 2
    assert "no result" in capsys.readouterr().err


def test_trace_dir_writes_a_transcript_per_task(tmp_path):
    assert main(["run", "--task", "paginate", "--provider", "oracle", "--trace-dir", str(tmp_path)]) == 0
    t = json.loads((tmp_path / "paginate.json").read_text())
    assert [c["tool"] for s in t for c in s["calls"]] == ["write_file", "run_tests", "finish"]
    assert "wrote paginate.py" in t[0]["calls"][0]["result"]


def test_missing_pytest_is_reported_instead_of_a_zero_score(monkeypatch, capsys):
    monkeypatch.setattr("coding_agent.__main__.pytest_available", lambda: False)
    assert main(["eval", "--provider", "oracle"]) == 2
    assert "pytest is not installed" in capsys.readouterr().err
