"""Tests for sync_dark.py. Run: pytest -q (needs only pytest; pytest-cov optional)."""
import re
import zipfile

import pytest

import sync_dark as sd
from palette import BORDER_MAP, DARK_PAGE, TEXT_MAP, TEXT_TARGET, contrast

W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
DOC = (f'<?xml version="1.0"?><w:document {W}><w:background w:color="FBF8F1"/><w:body>'
       '<w:p><w:r><w:rPr><w:color w:val="1C1C1C"/></w:rPr><w:t>body</w:t></w:r>'
       '<w:r><w:rPr><w:color w:val="6E5000" w:themeColor="hyperlink"/></w:rPr><w:t>link</w:t></w:r>'
       '<w:r><w:rPr><w:color w:val="2255AA"/><w:highlight w:val="yellow"/></w:rPr><w:t>blue edit</w:t></w:r>'
       '<w:r><w:rPr><w:color w:val="auto"/></w:rPr><w:t>auto</w:t></w:r></w:p>'
       '<w:tbl><w:tblPr><w:tblBorders><w:top w:val="single" w:color="9C7F35"/><w:bottom w:val="single" w:color="auto"/>'
       '<w:insideH w:val="single" w:color="DDDDDD"/></w:tblBorders></w:tblPr>'
       '<w:tr><w:tc><w:tcPr><w:shd w:val="clear" w:color="auto" w:fill="FFF2CC" w:themeFill="accent4"/></w:tcPr>'
       '<w:p><w:pPr><w:shd w:val="clear" w:fill="F2ECDD"/></w:pPr></w:p></w:tc></w:tr>'
       '<w:tr><w:tc><w:tcPr><w:shd w:val="clear" w:fill="auto"/></w:tcPr><w:p/></w:tc></w:tr></w:tbl>'
       '<w:sectPr><w:pgSz w:w="8640" w:h="12960"/></w:sectPr></w:body></w:document>')
HDR_EMPTY = f'<?xml version="1.0"?><w:hdr {W}><w:p/></w:hdr>'
HDR_PPR = f'<?xml version="1.0"?><w:hdr {W}><w:p w14:paraId="1"><w:pPr><w:jc w:val="center"/></w:pPr><w:r><w:t>Title</w:t></w:r></w:p></w:hdr>'
HDR_BARE = f'<?xml version="1.0"?><w:hdr {W}><w:p><w:r><w:t>x</w:t></w:r></w:p></w:hdr>'
HDR_NONE = f'<?xml version="1.0"?><w:hdr {W} xmlns:v="urn:schemas-microsoft-com:vml"></w:hdr>'
STYLES = (f'<?xml version="1.0"?><w:styles {W}><w:style w:styleId="H1"><w:rPr><w:color w:val="5C4300"/></w:rPr></w:style>'
          '<w:style w:styleId="Mine"><w:rPr><w:color w:val="FFEE00"/></w:rPr></w:style></w:styles>')


def make_docx(path, document=DOC, headers=(HDR_EMPTY, HDR_PPR, HDR_BARE, HDR_NONE), styles=STYLES):
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("[Content_Types].xml", "<Types/>")
        z.writestr("word/document.xml", document)
        z.writestr("word/styles.xml", styles)
        for i, h in enumerate(headers, 1):
            z.writestr(f"word/header{i}.xml", h)
        z.writestr("word/media/image1.png", b"\x89PNG not xml")
    return path


@pytest.fixture
def light(tmp_path):
    return make_docx(tmp_path / "book-light.docx")


def read(path, name):
    return zipfile.ZipFile(path).read(name).decode()


def test_palette_meets_targets_everywhere():
    for light_c, dark_c in TEXT_MAP.items():
        assert contrast(light_c, "FBF8F1") >= TEXT_TARGET and contrast(light_c, "FFFFFF") >= TEXT_TARGET
        assert contrast(dark_c, DARK_PAGE) >= TEXT_TARGET
    for light_c, dark_c in BORDER_MAP.items():
        assert contrast(light_c, "FBF8F1") >= 3 and contrast(dark_c, DARK_PAGE) >= 3
    assert len(set(TEXT_MAP)) == len(TEXT_MAP) == len(set(TEXT_MAP.values()))


def test_sync_recolours_every_part(light, tmp_path):
    out = tmp_path / "book-dark.docx"
    report = sd.sync(light, out)
    doc, styles = read(out, "word/document.xml"), read(out, "word/styles.xml")
    assert f'w:background w:color="{DARK_PAGE}"' in doc
    assert 'w:val="ECE6D6"' in doc and 'w:val="FFD700"' in doc
    assert "themeColor" not in doc and "themeFill" not in doc
    assert 'w:highlight w:val="darkYellow"' in doc
    assert 'w:fill="1A1A1A"' in doc and 'w:fill="auto"' in doc
    assert 'w:color="C9A84C"' in doc and '<w:bottom w:val="single" w:color="auto"/>' in doc
    assert 'w:val="E6C972"' in styles
    assert zipfile.ZipFile(out).read("word/media/image1.png") == b"\x89PNG not xml"
    assert report.mapped == 5 and "text 2255AA" in report.repaired and "auto auto" in report.repaired


def test_every_text_colour_in_output_reads_on_black(light, tmp_path):
    out = tmp_path / "dark.docx"
    sd.sync(light, out)
    xml = read(out, "word/document.xml") + read(out, "word/styles.xml")
    colours = re.findall(r'<w:color w:val="([0-9A-F]{6})"', xml)
    assert colours and all(contrast(c, DARK_PAGE) >= TEXT_TARGET for c in colours)
    fills = re.findall(r'w:fill="([0-9A-F]{6})"', read(out, "word/document.xml"))
    assert fills and all(contrast("ECE6D6", f) >= TEXT_TARGET for f in fills)


def test_print_panel_in_every_header(light, tmp_path):
    out = tmp_path / "dark.docx"
    sd.sync(light, out)
    for i in range(1, 5):
        h = read(out, f"word/header{i}.xml")
        assert h.count(sd.PANEL_ID) == 1 and 'xmlns:v="urn:schemas-microsoft-com:vml"' in h
        assert 'xmlns:o="urn:schemas-microsoft-com:office:office"' in h
        assert "width:450.0pt;height:666.0pt" in h
    assert read(out, "word/header2.xml").index("</w:pPr>") < read(out, "word/header2.xml").index(sd.PANEL_ID)
    assert sd.add_print_panel(read(out, "word/header1.xml"), 1, 1).count(sd.PANEL_ID) == 1  # idempotent


def test_page_colour_added_when_missing_and_default_size(tmp_path):
    doc = DOC.replace('<w:background w:color="FBF8F1"/>', "").replace('<w:pgSz w:w="8640" w:h="12960"/>', "")
    out = tmp_path / "d.docx"
    sd.sync(make_docx(tmp_path / "l.docx", doc, (HDR_EMPTY,)), out)
    assert f'<w:background w:color="{DARK_PAGE}"/>' in read(out, "word/document.xml")
    assert "width:630.0pt;height:810.0pt" in read(out, "word/header1.xml")


def test_adjust_and_darken_edges():
    assert sd.adjust_for_dark("FFFFFF") == "FFFFFF"
    assert contrast(sd.adjust_for_dark("000080"), DARK_PAGE) >= TEXT_TARGET
    assert sd.adjust_for_dark("101010", target=30) == "FFFFFF"
    assert sd.darken_fill("0A0A0A") == "0A0A0A"


def test_check_flags_weak_extra_colours(light):
    rows, ok = sd.check(light)
    assert ok is False
    assert any("extra colour FFEE00" in r and r.startswith("[!!]") for r in rows)
    # 2255AA reads at 6.7:1 on the light page: legible, but under the 7:1 target, so it is flagged too
    assert any("extra colour 2255AA" in r and r.startswith("[!!]") and "77A0E4" in r for r in rows)


def test_check_passes_on_palette_only(tmp_path):
    doc = re.sub(r'<w:r><w:rPr><w:color w:val="2255AA"/>.*?</w:r>', "", DOC)
    path = make_docx(tmp_path / "clean-light.docx", doc, styles=STYLES.replace("FFEE00", "1C1C1C"))
    rows, ok = sd.check(path)
    assert ok is True and all(r.startswith("[ok]") for r in rows)


def test_check_reports_palette_failures(monkeypatch, light):
    monkeypatch.setitem(sd.TEXT_MAP, "BBBBBB", "111111")
    monkeypatch.setitem(sd.BORDER_MAP, "FAFAFA", "0B0B0B")
    rows, ok = sd.check(light)
    assert ok is False and any(r.startswith("[!!] text BBBBBB") for r in rows)
    assert any(r.startswith("[!!] rule FAFAFA") for r in rows)


def test_watch_syncs_on_change_and_waits_for_word(light, tmp_path):
    out, log = tmp_path / "w-dark.docx", []
    sd.watch(light, out, interval=0, cycles=2, log=log.append)
    assert len(log) == 1 and out.exists()
    broken = tmp_path / "broken-light.docx"
    broken.write_bytes(b"not a zip yet")
    sd.watch(broken, tmp_path / "x.docx", interval=0, cycles=1, log=log.append)
    assert "waiting for Word" in log[-1]
    assert sd.watch(tmp_path / "missing.docx", out, interval=0, cycles=1, log=log.append) is None


def test_main_paths(light, tmp_path, capsys, monkeypatch):
    assert sd.main([str(light), "--check"]) == 1
    assert sd.main([str(light)]) == 1  # writes book-dark.docx, but the extra yellow fails the check
    assert (tmp_path / "book-dark.docx").exists()
    assert "other colours repaired" in capsys.readouterr().out
    with pytest.raises(SystemExit):
        sd.main([str(light), "-o", str(light)])
    calls = []

    def fake_watch(*a, **k):
        calls.append(a)
        raise KeyboardInterrupt
    monkeypatch.setattr(sd, "watch", fake_watch)
    assert sd.main([str(light), "--watch", "--interval", "0"]) == 0
    assert calls and "stopped" in capsys.readouterr().out


def test_main_returns_zero_for_clean_file(tmp_path):
    doc = re.sub(r'<w:r><w:rPr><w:color w:val="2255AA"/>.*?</w:r>', "", DOC)
    path = make_docx(tmp_path / "ok-light.docx", doc, styles=STYLES.replace("FFEE00", "1C1C1C"))
    assert sd.main([str(path), "-o", str(tmp_path / "ok-dark.docx")]) == 0


def test_script_entry_point(light, tmp_path, monkeypatch):
    import runpy, sys
    monkeypatch.setattr(sys, "argv", ["sync_dark.py", str(light), "--check"])
    with pytest.raises(SystemExit) as stop:
        runpy.run_path(sd.__file__, run_name="__main__")
    assert stop.value.code == 1
