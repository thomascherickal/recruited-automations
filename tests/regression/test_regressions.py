"""Regression tests: every bug fixed so far, and golden outputs that must not drift."""
import datetime as dt
import json
import pathlib

import pytest

import llm
from conftest import EXAMPLES, load

GOLDEN = pathlib.Path(__file__).with_name("golden")


def test_empty_name_never_counts_characters():
    with pytest.raises(ValueError):
        load("06_seo/aeo_probe.py").score_answer("abc", "")


def test_offer_typo_is_rejected_not_zeroed():
    with pytest.raises(ValueError, match="bonsu"):
        load("08_offer/offer_compare.py").total_comp({"base": 1, "bonsu": 5})


def test_script_tag_cannot_be_closed_early():
    tag = load("06_seo/schema_builder.py").to_script_tag({"name": "</script><script>alert(1)"})
    assert tag.count("</script>") == 1


def test_missing_openrouter_key_is_a_clear_error(monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="OPENROUTER_API_KEY"):
        llm.call("x", provider="openrouter")


def test_aeo_workflow_is_monthly():
    wf = (EXAMPLES.parent / ".github" / "workflows" / "aeo-probe.yml").read_text()
    assert 'cron: "0 5 1 * *"' in wf


def test_profile_audit_workflow_reads_secret_not_data_folder():
    wf = (EXAMPLES.parent / ".github" / "workflows" / "profile-audit.yml").read_text()
    assert "secrets.PROFILE_TEXT" in wf


def test_numbers_inside_words_are_not_numbers():
    import textutil
    assert textutil.numbers_in("gpt4o and v2.1 builds") == set()


def test_guarded_agent_cannot_escape_by_symlink_style_path(tmp_path):
    g = load("02_claude/guarded_agent.py")
    with pytest.raises(PermissionError):
        g.Sandbox(tmp_path).resolve("../outside.txt")


def test_golden_weekly_digest():
    md, _ = load("recruited.py").weekly(json.loads((EXAMPLES / "flywheel.example.json").read_text()),
                                         EXAMPLES, provider="mock", today=dt.date(2027, 1, 7))
    assert md == (GOLDEN / "weekly-digest.md").read_text()


def test_golden_schema_block():
    m = load("06_seo/schema_builder.py")
    tag = m.to_script_tag(m.build_jsonld("Ravi Kumar", "Data Engineer", "https://example.com",
                                         ["https://github.com/ravi"], ["Data pipelines"]))
    assert tag == (GOLDEN / "schema-block.html").read_text()


def test_golden_followup_calendar():
    f = load("07_outreach/followups.py")
    leads = json.loads((EXAMPLES / "leads.json").read_text())
    ics = f.to_ics(f.due(leads, dt.date(2027, 1, 7)), dt.date(2027, 1, 7))
    assert ics == (GOLDEN / "followups.ics").read_bytes().decode()
