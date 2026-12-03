"""Tests for sync_editions.py, the command line."""
import pathlib

import pytest

import sync_editions as cli
from conftest import make_docx, BODY


# main ------------------------------------------------------------------------------------------

def test_main_sync_both(tmp_path, capsys):
    light = make_docx(tmp_path / "RECRUITED-light-mode-manuscript.docx", BODY + '<w:color w:val="2255AA"/>')
    assert cli.main([str(light)]) == 1          # the extra colour fails the light-page check
    out = capsys.readouterr().out
    assert "dark-mode" in out and "KDP-6x9" in out and "text 2255AA ->" in out
    assert (tmp_path / "RECRUITED-dark-mode-manuscript.docx").exists()
    assert (tmp_path / "RECRUITED-KDP-6x9-manuscript.docx").exists()


def test_main_reports_the_palette_it_loaded(tmp_path, capsys):
    light = make_docx(tmp_path / "l.docx", BODY)
    cli.main([str(light), "--check"])
    first = capsys.readouterr().out.splitlines()[0]
    assert first.startswith("Dark page colour: 000000 (palette: ") and first.endswith("palette.py)")


def test_main_only_and_check(tmp_path, capsys):
    light = make_docx(tmp_path / "l.docx", BODY)
    assert cli.main([str(light), "--only", "kdp", "--kdp", str(tmp_path / "out.docx")]) == 0
    assert (tmp_path / "out.docx").exists() and not (tmp_path / "l-dark.docx").exists()
    assert cli.main([str(light), "--check"]) == 0
    weak = make_docx(tmp_path / "w.docx", '<w:color w:val="AAAAAA"/>')
    assert cli.main([str(weak), "--check"]) == 1


def test_main_refuses_to_overwrite_light(tmp_path):
    light = make_docx(tmp_path / "l.docx", BODY)
    with pytest.raises(SystemExit):
        cli.main([str(light), "--dark", str(light)])


def test_main_watch(tmp_path, monkeypatch, capsys):
    light = make_docx(tmp_path / "l.docx", BODY)
    seen = {}

    def fake_watch(path, outputs, interval):
        seen.update(path=path, outputs=outputs, interval=interval)
        raise KeyboardInterrupt

    monkeypatch.setattr(cli, "watch", fake_watch)
    assert cli.main([str(light), "--watch", "--interval", "0.1"]) == 0
    assert seen["interval"] == 0.1 and set(seen["outputs"]) == {"dark", "kdp"}
    assert "stopped" in capsys.readouterr().out


def test_module_runs_as_script(tmp_path):
    import runpy
    import sys
    light = make_docx(tmp_path / "l.docx", BODY)
    old = sys.argv
    sys.argv = ["sync_editions.py", str(light), "--check"]
    try:
        with pytest.raises(SystemExit) as e:
            runpy.run_path(str(pathlib.Path(cli.__file__)), run_name="__main__")
        assert e.value.code == 0
    finally:
        sys.argv = old
