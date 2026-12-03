"""Functional tests: Chapter 2, the Guarded Agent."""
import json

import pytest

from conftest import load, scripted


# ---------- Chapter 2: Guarded Agent ----------
def test_agent_uses_tools_then_answers(box):
    g = load("02_claude/guarded_agent.py")
    model = scripted('{"tool": "list_files"}',
                     'Sure: {"tool": "read_file", "args": {"path": "jd.txt"}}',
                     '{"tool": "search", "args": {"term": "kubernetes"}}',
                     '{"final": "Pitch the Kubernetes migration."}')
    out = g.run_agent("Match my proof to the JD", box, model_fn=model, log_path=box / "log" / "a.jsonl")
    assert out["stopped"] == "final" and out["steps"] == 4
    assert out["final"] == "Pitch the Kubernetes migration."
    assert "We need Kubernetes" in model.prompts[2]
    # exact search line: forward slashes on every OS, and the agent's own log is never listed
    assert 'search({"term": "kubernetes"}) -> ["jd.txt", "notes/p.txt"]' in model.prompts[3]
    lines = (box / "log" / "a.jsonl").read_text().splitlines()
    assert len(lines) == 4 and json.loads(lines[0])["tool"] == "list_files"


def test_agent_blocks_sandbox_escape_and_errors(box):
    g = load("02_claude/guarded_agent.py")
    out = g.run_agent("x", box, model_fn=scripted(
        '{"tool": "read_file", "args": {"path": "../../etc/passwd"}}',
        '{"tool": "read_file", "args": {"path": "notes"}}',
        '{"tool": "search", "args": {}}',
        "plain text answer"))
    results = [e.get("result", "") for e in out["log"]]
    assert results[0].startswith("DENIED") and "outside the sandbox" in results[0]
    assert results[1].startswith("ERROR") and results[2].startswith("ERROR")
    assert out["final"] == "plain text answer"


def test_agent_denies_tools_off_the_allowlist(box):
    g = load("02_claude/guarded_agent.py")
    out = g.run_agent("x", box, allowed=("list_files", "write_file"), model_fn=scripted(
        '{"tool": "read_file", "args": {"path": "jd.txt"}}',
        '{"tool": "write_file", "args": {"path": "x"}}',
        '{"final": "done"}'))
    assert out["log"][0]["result"].startswith("DENIED")
    assert out["log"][1]["result"].startswith("ERROR: unknown tool")


def test_agent_stops_at_step_cap(box):
    g = load("02_claude/guarded_agent.py")
    out = g.run_agent("x", box, max_steps=2, model_fn=scripted('{"tool": "list_files"}', '{"tool": "list_files"}'))
    assert out == {**out, "final": None, "stopped": "max_steps", "steps": 2}
    assert out["log"][-1]["stopped"] == "max_steps"


@pytest.mark.parametrize("reply,expected", [
    ('{"final": "a"}', {"final": "a"}),
    ('{"tool": "list_files"}', {"tool": "list_files"}),
    ('{"note": "no action"}', {"final": '{"note": "no action"}'}),
    ("{not json}", {"final": "{not json}"}),
    ("just words", {"final": "just words"}),
])
def test_parse_action(reply, expected):
    assert load("02_claude/guarded_agent.py").parse_action(reply) == expected


def test_agent_default_model_uses_llm(box, monkeypatch):
    g = load("02_claude/guarded_agent.py")
    monkeypatch.setenv("RECRUITED_PROVIDER", "mock")
    out = g.run_agent("x", box)
    assert out["final"] == "mock reply"


def test_agent_cli(run_cli, box, monkeypatch):
    monkeypatch.chdir(box)
    with pytest.raises(SystemExit) as stop:
        run_cli("02_claude/guarded_agent.py", "Summarise", "--root", box, "--provider", "mock",
                "--log", box / "agent.jsonl")
    assert stop.value.code == 0


def test_agent_cli_exit_code_on_step_cap(box, monkeypatch):
    g = load("02_claude/guarded_agent.py")
    monkeypatch.setattr(g.llm, "call", lambda *a, **k: '{"tool": "list_files"}')
    assert g.main(["x", "--root", str(box), "--max-steps", "1", "--log", str(box / "l.jsonl")]) == 1
