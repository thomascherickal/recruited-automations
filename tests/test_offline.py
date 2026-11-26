"""Offline tests. Every test runs with provider="mock": no keys, no network."""
import importlib.util
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def load(rel):
    path = ROOT / rel
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_mock_provider_returns_text():
    import llm
    assert llm.call("hello", provider="mock")


def test_unknown_provider_raises():
    import llm
    with pytest.raises(ValueError):
        llm.call("hello", provider="nope")


def test_call_json_validates_schema():
    import llm
    from schemas import FitScore
    out = llm.call_json("score me", FitScore, provider="mock")
    assert isinstance(out, FitScore)
    assert isinstance(out.match_score, int)


def test_default_provider_is_openrouter(monkeypatch):
    import config
    monkeypatch.delenv("RECRUITED_PROVIDER", raising=False)
    assert config.default_provider() == "openrouter"


def test_extract_positioning():
    m = load("01_positioning/extract_positioning.py")
    from schemas import Positioning
    assert isinstance(m.run("Ten years of Python.", provider="mock"), Positioning)


def test_fit_score_gemini_script_mock():
    m = load("03_gemini/gemini_fit.py")
    from schemas import FitScore
    assert isinstance(m.run("resume", "job description", provider="mock"), FitScore)


def test_jd_to_proof_agent_builds_command():
    m = load("02_claude/jd_to_proof_agent.py")
    cmd = m.build_command("prompt text")
    assert cmd[:2] == ["claude", "-p"]
    assert "--output-format" in cmd and "json" in cmd
    assert "--allowedTools" in cmd


def test_profile_audit():
    m = load("04_signal/profile_audit.py")
    from schemas import ProfileAudit
    assert isinstance(m.run("About section text", provider="mock"), ProfileAudit)


def test_case_study_writer():
    m = load("05_proof/case_study_writer.py")
    from schemas import CaseStudy
    assert isinstance(m.run("I cut build time by 40%.", provider="mock"), CaseStudy)


def test_schema_builder_jsonld():
    m = load("06_seo/schema_builder.py")
    ld = m.build_jsonld(name="Jane Doe", job_title="Data Engineer",
                        url="https://example.com", same_as=["https://github.com/jane"])
    assert ld["@type"] == "Person"
    assert ld["jobTitle"] == "Data Engineer"
    assert ld["sameAs"] == ["https://github.com/jane"]


def test_aeo_score_counts_mentions():
    m = load("06_seo/aeo_probe.py")
    assert m.score_answer("Jane Doe is a data engineer. Jane Doe writes.", "Jane Doe") == 2
    assert m.score_answer("Nobody here.", "Jane Doe") == 0


def test_inbox_triage_prefilter():
    m = load("07_outreach/inbox_triage.py")
    assert m.is_obvious_spam("Dear Candidate, URGENT requirement, share your resume")
    assert not m.is_obvious_spam("Saw your open-source work on the parser. Want to talk?")


def test_offer_total_comp():
    m = load("08_offer/offer_compare.py")
    offer = {"base": 100000, "bonus": 10000, "equity_per_year": 20000, "benefits": 5000}
    assert m.total_comp(offer) == 135000


def test_offer_compare_ranks_highest_first():
    m = load("08_offer/offer_compare.py")
    offers = {"A": {"base": 90000}, "B": {"base": 120000}}
    assert m.rank(offers)[0][0] == "B"
