"""
tests/test_cli.py - command-line error messages.
"""
import sys

import pytest

from grammaforge import cli


@pytest.mark.parametrize("present,missing", [
    ([], ["grammar.lark", "spec.yaml", "seeds/"]),
    (["grammar.lark", "spec.yaml"], ["seeds/"]),
])
def test_incomplete_dsl_folder_names_what_is_missing(tmp_path, monkeypatch, capsys, present, missing):
    dsl = tmp_path / "my_dsl"
    dsl.mkdir()
    for name in present:
        (dsl / name).write_text("", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["grammaforge", "--dsl", "my_dsl"])
    with pytest.raises(SystemExit) as exit_info:
        cli.main()
    assert exit_info.value.code == 2
    err = capsys.readouterr().err
    assert f"my_dsl is missing {', '.join(missing)}" in err
    assert not (tmp_path / "runs").exists()   # nothing was started


def test_unknown_dsl_folder_is_reported(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["grammaforge", "--dsl", "nope"])
    with pytest.raises(SystemExit) as exit_info:
        cli.main()
    assert exit_info.value.code == 2
    assert "nope is not a folder" in capsys.readouterr().err
