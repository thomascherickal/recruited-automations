"""Tests for sync_editions.py and palette.py (100% line and branch coverage)."""
import pathlib
import zipfile

import pytest

import palette
import sync_editions as se

NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def make_docx(path, body="", header=None, settings="<w:settings><w:displayBackgroundShape/></w:settings>",
              background=False, pgsz=True, bad=False):
    sect = '<w:sectPr><w:pgSz w:w="8640" w:h="12960"/></w:sectPr>' if pgsz else ""
    bg = '<w:background w:color="FBF8F1"/>' if background else ""
    doc = f'<w:document {NS}>{bg}<w:body>{body}{sect}</w:body></w:document>'
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        if not bad:
            z.writestr("word/document.xml", doc)
        z.writestr("word/settings.xml", settings)
        if header is not None:
            z.writestr("word/header1.xml", header)
        z.writestr("docProps/core.xml", "<cp/>")
    return path


def read(path, name):
    with zipfile.ZipFile(path) as z:
        return z.read(name).decode()


# palette ---------------------------------------------------------------------------------------

def test_palette_maps_and_contrast():
    assert palette.colour_map(palette.ROLES, "dark")["1C1C1C"] == "ECE6D6"
    assert palette.colour_map(palette.ROLES, "kdp")["1C1C1C"] == "000000"
    assert palette.colour_map(palette.FILLS, "kdp")[palette.LIGHT_PAGE] is None
    assert round(palette.contrast("000000", "FFFFFF"), 1) == 21.0
    assert palette.contrast("FFFFFF", "000000") == palette.contrast("000000", "FFFFFF")


@pytest.mark.parametrize("edition,bg", [("dark", palette.DARK_PAGE), ("kdp", palette.PAPER)])
def test_every_role_meets_target(edition, bg):
    for light, colour in palette.colour_map(palette.ROLES, edition).items():
        assert palette.contrast(colour, bg) >= palette.TEXT_TARGET
        assert palette.contrast(light, palette.LIGHT_PAGE) >= palette.TEXT_TARGET


# colour helpers --------------------------------------------------------------------------------

def test_shift_until_already_ok_and_directions():
    assert se.shift_until("abcdef", lambda c: True, 0.02) == "ABCDEF"
    lighter = se.shift_until("2255AA", lambda c: palette.contrast(c, "0A0A0A") >= 7, 0.02)
    assert palette.contrast(lighter, "0A0A0A") >= 7
    darker = se.shift_until("FFCC00", lambda c: palette.contrast(c, "FFFFFF") >= 7, -0.02)
    assert palette.contrast(darker, "FFFFFF") >= 7


def test_shift_until_falls_back_when_impossible():
    assert se.shift_until("808080", lambda c: False, 0.02) == "FFFFFF"
    assert se.shift_until("808080", lambda c: False, -0.02) == "000000"
    # starting at the extremes and moving inward still terminates
    assert se.shift_until("000000", lambda c: False, 0.5) == "FFFFFF"
    assert se.shift_until("FFFFFF", lambda c: False, -0.5) == "000000"
    # extremes moving outward cannot change, so fall back immediately
    assert se.shift_until("FFFFFF", lambda c: False, 0.5) == "FFFFFF"


def test_edition_fix_fill_targets():
    dark, kdp = se.Edition("dark"), se.Edition("kdp")
    assert palette.contrast(dark.auto_text, dark.fix_fill("EEEEEE")) >= 7
    assert palette.contrast("000000", kdp.fix_fill("333333")) >= 7


# convert_xml -----------------------------------------------------------------------------------

RUNS = ('<w:color w:val="1C1C1C" w:themeColor="text1"/><w:color w:val="2255AA"/><w:color w:val="auto"/>'
        '<w:shd w:val="clear" w:fill="F2ECDD"/><w:shd w:val="clear" w:fill="FFFF99"/><w:shd w:fill="auto"/>'
        '<w:bottom w:val="single" w:color="9C7F35"/><w:top w:val="single" w:color="DDDDDD"/>'
        '<w:left w:val="single" w:color="auto"/><w:highlight w:val="yellow"/><w:highlight w:val="none"/>')


def test_convert_dark():
    r = se.Report("dark")
    out = se.convert_xml(RUNS, se.Edition("dark"), r)
    assert 'w:val="ECE6D6"' in out and "themeColor" not in out
    assert 'w:fill="1A1A1A"' in out and 'w:color="C9A84C"' in out
    assert 'w:val="darkYellow"' in out and 'w:val="none"' in out
    assert 'w:fill="auto"' in out and 'w:color="auto"' in out
    assert r.mapped == 3
    assert {"text auto", "text 2255AA", "fill FFFF99", "border DDDDDD"} == set(r.repaired)


def test_convert_kdp():
    r = se.Report("kdp")
    out = se.convert_xml(RUNS, se.Edition("kdp"), r)
    assert 'w:val="000000"' in out and 'w:val="auto"' in out
    assert 'w:fill="F2F2F2"' in out and 'w:color="000000"' in out
    assert 'w:val="yellow"' in out
    assert palette.contrast(r.repaired["text 2255AA"], "FFFFFF") >= 7
    assert palette.contrast(r.repaired["border DDDDDD"], "FFFFFF") >= 3
    assert palette.contrast("000000", r.repaired["fill FFFF99"]) >= 7
    assert "text auto" not in r.repaired


# page colour and panel -------------------------------------------------------------------------

def test_set_page_colour_all_paths():
    doc = f"<w:document {NS}><w:body/></w:document>"
    added = se.set_page_colour(doc, "0A0A0A")
    assert '<w:background w:color="0A0A0A"/>' in added
    assert se.set_page_colour(added.replace("0A0A0A", "FBF8F1"), "0A0A0A").count("0A0A0A") == 1
    assert "<w:background" not in se.set_page_colour(added, None)


def test_page_size_pt():
    assert se.page_size_pt('<w:pgSz w:w="8640" w:h="12960"/>') == (432.0, 648.0)
    assert se.page_size_pt("<w:body/>") == (612.0, 792.0)


@pytest.mark.parametrize("hdr", [
    f"<w:hdr {NS}></w:hdr>",
    f"<w:hdr {NS}><w:p/></w:hdr>",
    f'<w:hdr {NS}><w:p w:rsidR="1"><w:pPr><w:jc w:val="center"/></w:pPr><w:r><w:t>X</w:t></w:r></w:p></w:hdr>',
    f'<w:hdr {NS} xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office">'
    f"<w:p><w:r><w:t>X</w:t></w:r></w:p></w:hdr>",
])
def test_add_and_remove_print_panel(hdr):
    out = se.add_print_panel(hdr, 432, 648)
    assert out.count(se.PANEL_ID) == 1
    assert out.count('xmlns:v=') == 1 and out.count('xmlns:o=') == 1
    assert "width:450pt" in out
    assert se.add_print_panel(out, 432, 648) == out
    assert se.PANEL_ID not in se.remove_print_panel(out)


# build / sync ----------------------------------------------------------------------------------

BODY = '<w:p><w:r><w:rPr><w:color w:val="6E5000"/></w:rPr><w:t>link</w:t></w:r></w:p>'
HDR = f"<w:hdr {NS}><w:p><w:r><w:t>RECRUITED</w:t></w:r></w:p></w:hdr>"


def test_build_dark_and_kdp(tmp_path):
    light = make_docx(tmp_path / "book-light-mode.docx", BODY, HDR)
    dark = se.build(light, tmp_path / "d.docx", "dark")
    assert dark.mapped == 1
    doc = read(tmp_path / "d.docx", "word/document.xml")
    assert 'w:val="FFD700"' in doc and '<w:background w:color="0A0A0A"/>' in doc
    assert se.PANEL_ID in read(tmp_path / "d.docx", "word/header1.xml")
    assert "<w:displayBackgroundShape/>" in read(tmp_path / "d.docx", "word/settings.xml")
    assert read(tmp_path / "d.docx", "docProps/core.xml") == "<cp/>"

    # a KDP build made from a file that already has a page colour and a panel loses both
    se.build(tmp_path / "d.docx", tmp_path / "k.docx", "kdp")
    doc = read(tmp_path / "k.docx", "word/document.xml")
    assert "<w:background" not in doc
    assert se.PANEL_ID not in read(tmp_path / "k.docx", "word/header1.xml")
    assert "<w:displayBackgroundShape/>" not in read(tmp_path / "k.docx", "word/settings.xml")


def test_default_names_and_sync(tmp_path):
    light = make_docx(tmp_path / "RECRUITED-light-mode-manuscript.docx", BODY)
    assert se.default_name(light, "dark").name == "RECRUITED-dark-mode-manuscript.docx"
    assert se.default_name(light, "kdp").name == "RECRUITED-KDP-6x9-manuscript.docx"
    assert se.default_name(tmp_path / "x.docx", "kdp").name == "x-kdp.docx"
    reports = se.sync(light, {"dark": tmp_path / "a.docx", "kdp": tmp_path / "b.docx"})
    assert set(reports) == {"dark", "kdp"} and (tmp_path / "b.docx").exists()


# check -----------------------------------------------------------------------------------------

def test_check_clean_and_extra_colours(tmp_path):
    clean = make_docx(tmp_path / "c.docx", BODY)
    rows, ok = se.check(clean)
    assert ok and all(r.startswith("[ok]") for r in rows)
    weak = make_docx(tmp_path / "w.docx", BODY + '<w:color w:val="AAAAAA"/><w:color w:val="111111"/>')
    rows, ok = se.check(weak)
    assert not ok
    assert any(r.startswith("[!!] extra colour AAAAAA") for r in rows)
    assert any(r.startswith("[ok] extra colour 111111") for r in rows)


# watch -----------------------------------------------------------------------------------------

def test_watch_syncs_once_per_change(tmp_path, monkeypatch):
    monkeypatch.setattr(se.time, "sleep", lambda s: None)
    light = make_docx(tmp_path / "l.docx", BODY)
    logs = []
    stamp = se.watch(light, {"kdp": tmp_path / "k.docx"}, cycles=3, log=logs.append)
    assert stamp == light.stat().st_mtime_ns
    assert len(logs) == 1 and logs[0].startswith("synced kdp")


def test_watch_missing_and_half_saved(tmp_path, monkeypatch):
    monkeypatch.setattr(se.time, "sleep", lambda s: None)
    logs = []
    assert se.watch(tmp_path / "none.docx", {"kdp": tmp_path / "k.docx"}, cycles=1, log=logs.append) is None
    assert logs == []
    bad = make_docx(tmp_path / "bad.docx", bad=True)
    assert se.watch(bad, {"kdp": tmp_path / "k.docx"}, cycles=2, log=logs.append) is None
    assert len(logs) == 2 and "KeyError" in logs[0]


def test_watch_unbounded_loop_stops_on_interrupt(tmp_path, monkeypatch):
    calls = []

    def fake_sleep(s):
        calls.append(s)
        raise KeyboardInterrupt

    monkeypatch.setattr(se.time, "sleep", fake_sleep)
    with pytest.raises(KeyboardInterrupt):
        se.watch(tmp_path / "none.docx", {}, interval=0.5, log=lambda m: None)
    assert calls == [0.5]


# main ------------------------------------------------------------------------------------------

def test_main_sync_both(tmp_path, capsys):
    light = make_docx(tmp_path / "RECRUITED-light-mode-manuscript.docx", BODY + '<w:color w:val="2255AA"/>')
    assert se.main([str(light)]) == 1          # the extra colour fails the light-page check
    out = capsys.readouterr().out
    assert "dark-mode" in out and "KDP-6x9" in out and "text 2255AA ->" in out
    assert (tmp_path / "RECRUITED-dark-mode-manuscript.docx").exists()
    assert (tmp_path / "RECRUITED-KDP-6x9-manuscript.docx").exists()


def test_main_only_and_check(tmp_path, capsys):
    light = make_docx(tmp_path / "l.docx", BODY)
    assert se.main([str(light), "--only", "kdp", "--kdp", str(tmp_path / "out.docx")]) == 0
    assert (tmp_path / "out.docx").exists() and not (tmp_path / "l-dark.docx").exists()
    assert se.main([str(light), "--check"]) == 0
    weak = make_docx(tmp_path / "w.docx", '<w:color w:val="AAAAAA"/>')
    assert se.main([str(weak), "--check"]) == 1


def test_main_refuses_to_overwrite_light(tmp_path):
    light = make_docx(tmp_path / "l.docx", BODY)
    with pytest.raises(SystemExit):
        se.main([str(light), "--dark", str(light)])


def test_main_watch(tmp_path, monkeypatch, capsys):
    light = make_docx(tmp_path / "l.docx", BODY)
    seen = {}

    def fake_watch(path, outputs, interval):
        seen.update(path=path, outputs=outputs, interval=interval)
        raise KeyboardInterrupt

    monkeypatch.setattr(se, "watch", fake_watch)
    assert se.main([str(light), "--watch", "--interval", "0.1"]) == 0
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
            runpy.run_path(str(pathlib.Path(se.__file__)), run_name="__main__")
        assert e.value.code == 0
    finally:
        sys.argv = old
