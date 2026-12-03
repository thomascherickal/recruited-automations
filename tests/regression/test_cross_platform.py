"""Regression tests for bugs first seen on Windows. Each one reproduces the Windows behaviour on any OS."""
import pathlib
import shutil

import pytest

from conftest import ROOT, load, scripted


def test_relative_paths_use_forward_slashes_even_for_windows_paths():
    tools = load("02_claude/agent_tools.py")
    win = pathlib.PureWindowsPath(r"C:\Users\me\box\notes\p.txt")
    assert tools.relative_posix(win, pathlib.PureWindowsPath(r"C:\Users\me\box")) == "notes/p.txt"


def test_reading_a_folder_is_an_error_even_when_the_os_says_permission_denied(box, monkeypatch):
    def windows_read_text(self, *a, **k):  # Windows raises PermissionError for a folder
        raise PermissionError(13, "Permission denied", str(self))
    monkeypatch.setattr(pathlib.Path, "read_text", windows_read_text)
    g = load("02_claude/guarded_agent.py")
    out = g.run_agent("x", box, model_fn=scripted('{"tool": "read_file", "args": {"path": "notes"}}', "done"))
    assert out["log"][0]["result"].startswith("ERROR") and "is a folder" in out["log"][0]["result"]


def test_agent_never_lists_or_reads_its_own_audit_log(box):
    g = load("02_claude/guarded_agent.py")
    model = scripted('{"tool": "list_files"}', '{"tool": "read_file", "args": {"path": "log/a.jsonl"}}', "done")
    out = g.run_agent("x", box, model_fn=model, log_path=box / "log" / "a.jsonl")
    assert out["log"][0]["result"] == "['jd.txt', 'notes/p.txt']"
    assert out["log"][1]["result"].startswith("DENIED") and "audit log" in out["log"][1]["result"]


@pytest.mark.parametrize("found", [r"C:\npm\claude.cmd", "/opt/homebrew/bin/claude", "/usr/bin/claude"])
def test_claude_cli_is_started_by_full_path(monkeypatch, found):
    monkeypatch.setattr(shutil, "which", lambda name: found)
    assert load("02_claude/jd_to_proof_agent.py").build_command("p")[0] == found


def test_smoke_filters_match_real_script_names():
    smoke = load("tests/smoke/test_smoke.py")
    assert smoke.OPTIONAL <= set(smoke.SCRIPTS) and "\\" not in "".join(smoke.SCRIPTS)


def test_golden_files_keep_their_bytes_on_every_checkout():
    rules = (ROOT / ".gitattributes").read_text()
    assert "tests/regression/golden/** -text" in rules


def test_calendar_and_llms_txt_are_written_without_newline_translation(run_cli, tmp_path, monkeypatch):
    """Windows turns each \\n into \\r\\n when writing text, which made the .ics file's \\r\\n into \\r\\r\\n."""
    seen = []
    real = pathlib.Path.write_text
    monkeypatch.setattr(pathlib.Path, "write_text", lambda self, data, **k: seen.append(k) or real(self, data, **k))
    (tmp_path / "leads.json").write_bytes(b"[]")
    (tmp_path / "site.json").write_bytes(b'{"name": "R", "summary": "S", "links": []}')
    run_cli("07_outreach/followups.py", tmp_path / "leads.json", "--ics", tmp_path / "f.ics", "--today", "2027-01-07")
    run_cli("06_seo/llms_txt.py", tmp_path / "site.json", "--out", tmp_path / "llms.txt")
    assert [k.get("newline") for k in seen] == ["", ""] and b"\r\r\n" not in (tmp_path / "f.ics").read_bytes()
