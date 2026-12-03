"""Chapter 3 to 5 scripts, called as functions and from the command line."""
from conftest import load
from schemas import CaseStudy, FitScore, ProfileAudit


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
