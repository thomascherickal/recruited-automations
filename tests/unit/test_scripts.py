"""Every chapter script, called as a function and from the command line."""
import asyncio
import json
import subprocess
import types

import pytest

from conftest import load
from schemas import CaseStudy, FitScore, InboxVerdict, Positioning, ProfileAudit


@pytest.fixture
def text_file(tmp_path):
    def _make(name, body):
        path = tmp_path / name
        path.write_text(body)
        return path
    return _make


# ---------- Chapter 1 ----------

def test_extract_positioning():
    m = load("01_positioning/extract_positioning.py")
    assert isinstance(m.run("Ten years of Python.", provider="mock"), Positioning)


def test_extract_positioning_cli(run_cli, text_file):
    out = run_cli("01_positioning/extract_positioning.py", text_file("r.txt", "resume"), "--provider", "mock")
    assert Positioning.model_validate_json(out)


# ---------- Chapter 2 ----------

def test_jd_to_proof_agent_builds_command():
    m = load("02_claude/jd_to_proof_agent.py")
    assert m.build_command("prompt text") == ["claude", "-p", "prompt text", "--output-format", "json",
                                             "--allowedTools", "Read"]


def test_jd_to_proof_agent_cli(run_cli, monkeypatch):
    seen = {}

    def fake_run(cmd, **kwargs):
        seen.update(cmd=cmd, cwd=kwargs["cwd"])
        return types.SimpleNamespace(stdout=json.dumps({"result": "Proof brief"}))

    monkeypatch.setattr(subprocess, "run", fake_run)
    with pytest.raises(SystemExit) as stop:
        run_cli("02_claude/jd_to_proof_agent.py")
    assert stop.value.code is None
    assert seen["cmd"][:2] == ["claude", "-p"] and "data/jd.txt" in seen["cmd"][2]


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


# ---------- Chapter 3 ----------

def test_fit_score_mock():
    m = load("03_gemini/gemini_fit.py")
    assert isinstance(m.run("resume", "job description", provider="mock"), FitScore)


def test_fit_score_cli(run_cli, text_file):
    out = run_cli("03_gemini/gemini_fit.py", text_file("r.txt", "resume"), text_file("j.txt", "jd"),
                  "--provider", "mock")
    assert FitScore.model_validate_json(out)


def test_adk_radar_pipeline(fake_module):
    class Agent:
        def __init__(self, **kwargs):
            self.__dict__.update(kwargs)

    fake_module("google.adk.agents.llm_agent", LlmAgent=Agent)
    fake_module("google.adk.agents.sequential_agent", SequentialAgent=Agent)
    m = load("03_gemini/adk_radar/agent.py")
    assert [a.name for a in m.root_agent.sub_agents] == ["Scout", "Writer"]
    assert m.scout.output_key == "roles" and "{roles}" in m.writer.instruction


# ---------- Chapter 4 ----------

def test_profile_audit():
    m = load("04_signal/profile_audit.py")
    assert isinstance(m.run("About section text", provider="mock"), ProfileAudit)


def test_profile_audit_cli(run_cli, text_file):
    out = run_cli("04_signal/profile_audit.py", text_file("p.txt", "profile"), "--provider", "mock")
    assert ProfileAudit.model_validate_json(out)


# ---------- Chapter 5 ----------

def test_case_study_writer():
    m = load("05_proof/case_study_writer.py")
    assert isinstance(m.run("I cut build time by 40%.", provider="mock"), CaseStudy)


def test_case_study_writer_cli(run_cli, text_file):
    out = run_cli("05_proof/case_study_writer.py", text_file("n.txt", "notes"), "--provider", "mock")
    assert CaseStudy.model_validate_json(out)


# ---------- Chapter 6 ----------

def test_schema_builder_jsonld():
    m = load("06_seo/schema_builder.py")
    ld = m.build_jsonld(name="Jane Doe", job_title="Data Engineer", url="https://example.com",
                        same_as=["https://github.com/jane"], knows_about=["Python", "dbt"])
    assert ld["@type"] == "Person" and ld["jobTitle"] == "Data Engineer"
    assert ld["sameAs"] == ["https://github.com/jane"] and ld["knowsAbout"] == ["Python", "dbt"]


def test_schema_builder_omits_empty_lists():
    m = load("06_seo/schema_builder.py")
    ld = m.build_jsonld("Jane", "Engineer", "https://example.com")
    assert "sameAs" not in ld and "knowsAbout" not in ld


def test_schema_builder_escapes_closing_tag():
    m = load("06_seo/schema_builder.py")
    tag = m.to_script_tag({"name": "x</script><b>"})
    assert tag.count("</script>") == 1 and "<\\/script>" in tag


def test_schema_builder_cli(run_cli):
    out = run_cli("06_seo/schema_builder.py", "--name", "Jane", "--title", "Engineer",
                  "--url", "https://example.com", "--same-as", "https://github.com/jane",
                  "--knows-about", "Python")
    body = out.split("\n", 1)[1].rsplit("</script>", 1)[0]
    ld = json.loads(body)
    assert ld["sameAs"] == ["https://github.com/jane"] and ld["knowsAbout"] == ["Python"]


def test_aeo_score_counts_mentions():
    m = load("06_seo/aeo_probe.py")
    assert m.score_answer("Jane Doe is a data engineer. JANE DOE writes.", "Jane Doe") == 2
    assert m.score_answer("Nobody here.", "Jane Doe") == 0


def test_aeo_score_rejects_empty_name():
    m = load("06_seo/aeo_probe.py")
    with pytest.raises(ValueError):
        m.score_answer("anything", "  ")


def test_aeo_probe_cli(run_cli):
    out = run_cli("06_seo/aeo_probe.py", "--name", "mock", "--question", "Who?", "--provider", "mock")
    assert out.strip() == "mock mentioned 1 time(s)"


# ---------- Chapter 7 ----------

def test_inbox_triage_prefilter():
    m = load("07_outreach/inbox_triage.py")
    assert m.is_obvious_spam("Dear Candidate, URGENT requirement, share your resume")
    assert not m.is_obvious_spam("Saw your open-source work on the parser. Want to talk?")


def test_inbox_triage_spam_skips_model(monkeypatch):
    m = load("07_outreach/inbox_triage.py")
    monkeypatch.setattr(m.llm, "call_json", lambda *a, **k: pytest.fail("model was called"))
    verdict = m.triage("Immediate joiner needed")
    assert verdict.keep is False and "mass-mail" in verdict.reason


def test_inbox_triage_uses_model():
    m = load("07_outreach/inbox_triage.py")
    assert isinstance(m.triage("Loved your parser talk.", provider="mock"), InboxVerdict)


def test_inbox_triage_cli(run_cli, text_file):
    out = run_cli("07_outreach/inbox_triage.py", text_file("m.txt", "Dear candidate"), "--provider", "mock")
    assert InboxVerdict.model_validate_json(out).keep is False


# ---------- Chapter 8 ----------

def test_offer_total_comp():
    m = load("08_offer/offer_compare.py")
    assert m.total_comp({"base": 100000, "bonus": 10000, "equity_per_year": 20000, "benefits": 5000}) == 135000


def test_offer_total_comp_rejects_typos():
    m = load("08_offer/offer_compare.py")
    with pytest.raises(ValueError, match="bonsu"):
        m.total_comp({"base": 1, "bonsu": 2})


def test_offer_compare_ranks_highest_first():
    m = load("08_offer/offer_compare.py")
    assert m.rank({"A": {"base": 90000}, "B": {"base": 120000}}) == [("B", 120000), ("A", 90000)]


def test_offer_compare_cli(run_cli, text_file):
    path = text_file("o.json", json.dumps({"A": {"base": 90000}, "B": {"base": 120000, "bonus": 5000}}))
    assert run_cli("08_offer/offer_compare.py", path).splitlines() == ["B: 125,000", "A: 90,000"]
