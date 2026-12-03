"""Chapter 1 and 2 scripts, called as functions and from the command line."""
import asyncio
import json
import shutil
import subprocess
import types

import pytest

from conftest import load
from schemas import Positioning


# ---------- Chapter 1 ----------

def test_extract_positioning():
    m = load("01_positioning/extract_positioning.py")
    assert isinstance(m.run("Ten years of Python.", provider="mock"), Positioning)


def test_extract_positioning_cli(run_cli, text_file):
    out = run_cli("01_positioning/extract_positioning.py", text_file("r.txt", "resume"), "--provider", "mock")
    assert Positioning.model_validate_json(out)


# ---------- Chapter 2 ----------

def test_jd_to_proof_agent_builds_command(monkeypatch):
    monkeypatch.setattr(shutil, "which", lambda name: None)
    m = load("02_claude/jd_to_proof_agent.py")
    assert m.build_command("prompt text") == ["claude", "-p", "prompt text", "--output-format", "json",
                                             "--allowedTools", "Read"]


def test_jd_to_proof_agent_cli(run_cli, monkeypatch):
    seen = {}

    def fake_run(cmd, **kwargs):
        seen.update(cmd=cmd, cwd=kwargs["cwd"])
        return types.SimpleNamespace(stdout=json.dumps({"result": "Proof brief"}))

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setattr(shutil, "which", lambda name: r"C:\npm\claude.cmd")  # as on Windows
    with pytest.raises(SystemExit) as stop:
        run_cli("02_claude/jd_to_proof_agent.py")
    assert stop.value.code is None
    assert seen["cmd"][:2] == [r"C:\npm\claude.cmd", "-p"] and "data/jd.txt" in seen["cmd"][2]


def test_jd_to_proof_agent_prints_result(run_cli, monkeypatch, capsys):
    monkeypatch.setattr(subprocess, "run",
                        lambda cmd, **k: types.SimpleNamespace(stdout='{"result": "Proof brief"}'))
    with pytest.raises(SystemExit):
        run_cli("02_claude/jd_to_proof_agent.py")
    assert "Proof brief" in capsys.readouterr().out


def test_agent_sdk_example(run_cli, fake_module):
    seen = {}

    class ResultMessage:
        def __init__(self, result):
            self.result = result

    class ClaudeAgentOptions:
        def __init__(self, **kwargs):
            seen["options"] = kwargs

    async def query(prompt, options):
        seen["prompt"] = prompt
        yield "a tool call, ignored"
        yield ResultMessage("SDK brief")

    fake_module("claude_agent_sdk", ClaudeAgentOptions=ClaudeAgentOptions,
                ResultMessage=ResultMessage, query=query)
    out = run_cli("02_claude/agent_sdk_example.py")
    assert out.strip() == "SDK brief"
    assert seen["options"]["allowed_tools"] == ["Read"]
    assert "data/jd.txt" in seen["prompt"]

    # Imported (not run), it must not start the agent on its own.
    seen.clear()
    m = load("02_claude/agent_sdk_example.py")
    assert seen == {}
    asyncio.run(m.main())
    assert "data/jd.txt" in seen["prompt"]
