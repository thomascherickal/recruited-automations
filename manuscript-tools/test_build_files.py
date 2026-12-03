"""Tests for how build.py writes files, on Windows, macOS, Linux and ChromeOS alike."""
import stat
import zipfile

import build
from conftest import BODY, make_docx


def test_existing_output_is_replaced(tmp_path):
    light = make_docx(tmp_path / "l.docx", BODY)
    out = tmp_path / "k.docx"
    out.write_text("an old, broken file")  # os.replace must overwrite this on Windows too
    build.build(light, out, "kdp")
    assert zipfile.is_zipfile(out)


def test_output_keeps_the_light_files_permissions(tmp_path):
    light = make_docx(tmp_path / "l.docx", BODY)
    light.chmod(0o644)
    out = tmp_path / "d.docx"
    build.build(light, out, "dark")
    assert stat.S_IMODE(out.stat().st_mode) == stat.S_IMODE(light.stat().st_mode)


def test_no_temporary_files_are_left_behind(tmp_path):
    light = make_docx(tmp_path / "l.docx", BODY)
    build.sync(light, {"dark": tmp_path / "d.docx", "kdp": tmp_path / "k.docx"})
    assert sorted(p.name for p in tmp_path.iterdir()) == ["d.docx", "k.docx", "l.docx"]
