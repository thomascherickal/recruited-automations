"""Tests for build.py and check.py: whole editions, --watch and the contrast report."""
import pytest

import build
import check
import page
from conftest import make_docx, read, BODY, HDR


# build / sync ----------------------------------------------------------------------------------


def test_build_dark_and_kdp(tmp_path):
    light = make_docx(tmp_path / "book-light-mode.docx", BODY, HDR)
    dark = build.build(light, tmp_path / "d.docx", "dark")
    assert dark.mapped == 1
    doc = read(tmp_path / "d.docx", "word/document.xml")
    assert 'w:val="FFD700"' in doc and '<w:background w:color="0A0A0A"/>' in doc
    assert page.PANEL_ID in read(tmp_path / "d.docx", "word/header1.xml")
    assert "<w:displayBackgroundShape/>" in read(tmp_path / "d.docx", "word/settings.xml")
    assert read(tmp_path / "d.docx", "docProps/core.xml") == "<cp/>"

    # a KDP build made from a file that already has a page colour and a panel loses both
    build.build(tmp_path / "d.docx", tmp_path / "k.docx", "kdp")
    doc = read(tmp_path / "k.docx", "word/document.xml")
    assert "<w:background" not in doc
    assert page.PANEL_ID not in read(tmp_path / "k.docx", "word/header1.xml")
    assert "<w:displayBackgroundShape/>" not in read(tmp_path / "k.docx", "word/settings.xml")


def test_default_names_and_sync(tmp_path):
    light = make_docx(tmp_path / "RECRUITED-light-mode-manuscript.docx", BODY)
    assert build.default_name(light, "dark").name == "RECRUITED-dark-mode-manuscript.docx"
    assert build.default_name(light, "kdp").name == "RECRUITED-KDP-6x9-manuscript.docx"
    assert build.default_name(tmp_path / "x.docx", "kdp").name == "x-kdp.docx"
    reports = build.sync(light, {"dark": tmp_path / "a.docx", "kdp": tmp_path / "b.docx"})
    assert set(reports) == {"dark", "kdp"} and (tmp_path / "b.docx").exists()


# check -----------------------------------------------------------------------------------------

def test_check_clean_and_extra_colours(tmp_path):
    clean = make_docx(tmp_path / "c.docx", BODY)
    rows, ok = check.check(clean)
    assert ok and all(r.startswith("[ok]") for r in rows)
    weak = make_docx(tmp_path / "w.docx", BODY + '<w:color w:val="AAAAAA"/><w:color w:val="111111"/>')
    rows, ok = check.check(weak)
    assert not ok
    assert any(r.startswith("[!!] extra colour AAAAAA") for r in rows)
    assert any(r.startswith("[ok] extra colour 111111") for r in rows)


# watch -----------------------------------------------------------------------------------------

def test_watch_syncs_once_per_change(tmp_path, monkeypatch):
    monkeypatch.setattr(build.time, "sleep", lambda s: None)
    light = make_docx(tmp_path / "l.docx", BODY)
    logs = []
    stamp = build.watch(light, {"kdp": tmp_path / "k.docx"}, cycles=3, log=logs.append)
    assert stamp == light.stat().st_mtime_ns
    assert len(logs) == 1 and logs[0].startswith("synced kdp")


def test_watch_missing_and_half_saved(tmp_path, monkeypatch):
    monkeypatch.setattr(build.time, "sleep", lambda s: None)
    logs = []
    assert build.watch(tmp_path / "none.docx", {"kdp": tmp_path / "k.docx"}, cycles=1, log=logs.append) is None
    assert logs == []
    bad = make_docx(tmp_path / "bad.docx", bad=True)
    assert build.watch(bad, {"kdp": tmp_path / "k.docx"}, cycles=2, log=logs.append) is None
    assert len(logs) == 2 and "KeyError" in logs[0]


def test_watch_unbounded_loop_stops_on_interrupt(tmp_path, monkeypatch):
    calls = []

    def fake_sleep(s):
        calls.append(s)
        raise KeyboardInterrupt

    monkeypatch.setattr(build.time, "sleep", fake_sleep)
    with pytest.raises(KeyboardInterrupt):
        build.watch(tmp_path / "none.docx", {}, interval=0.5, log=lambda m: None)
    assert calls == [0.5]
