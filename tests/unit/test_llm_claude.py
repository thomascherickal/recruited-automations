"""Unit tests: llm.py Claude Code provider."""
import json
import shutil
import subprocess
import types

import pytest

import config
import llm


# ---------- claude ----------

@pytest.fixture(autouse=True)
def no_claude_installed(monkeypatch):
    """Pretend Claude Code is not on PATH, so commands start with the bare name on every OS."""
    monkeypatch.setattr(shutil, "which", lambda name: None)


@pytest.mark.parametrize("found,expected", [
    (r"C:\Users\me\AppData\Roaming\npm\claude.CMD", r"C:\Users\me\AppData\Roaming\npm\claude.CMD"),
    ("/usr/local/bin/claude", "/usr/local/bin/claude"),
    (None, "claude"),
])
def test_claude_bin_uses_the_full_path_when_found(monkeypatch, found, expected):
    monkeypatch.setattr(shutil, "which", lambda name: found if name == "claude" else None)
    assert llm.claude_bin() == expected

def test_claude_builds_full_command(monkeypatch):
    seen = {}

    def fake_run(cmd, **kwargs):
        seen["cmd"] = cmd
        assert kwargs["check"] is True
        return types.SimpleNamespace(stdout=json.dumps({"result": "done"}))

    monkeypatch.setattr(subprocess, "run", fake_run)
    assert llm.call("p", provider="claude", system="sys", model="opus") == "done"
    assert seen["cmd"] == ["claude", "-p", "p", "--output-format", "json",
                           "--model", "opus", "--append-system-prompt", "sys"]


def test_claude_minimal_command(monkeypatch):
    seen = {}

    def fake_run(cmd, **kwargs):
        seen["cmd"] = cmd
        return types.SimpleNamespace(stdout='{"result": "ok"}')

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setitem(config.MODELS, "claude", "")
    assert llm.call("p", provider="claude") == "ok"
    assert seen["cmd"] == ["claude", "-p", "p", "--output-format", "json"]
