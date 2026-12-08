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
