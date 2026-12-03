"""Integration tests: several modules working together, offline, with the mock provider."""
import datetime as dt
import json

import pytest

from conftest import EXAMPLES, load

TODAY = dt.date(2027, 1, 7)
CFG = json.loads((EXAMPLES / "flywheel.example.json").read_text())


def test_weekly_runs_every_stage():
    r = load("recruited.py")
    md, summary = r.weekly(CFG, EXAMPLES, provider="mock", today=TODAY)
    assert summary == {"headline_score": 100, "profile_score": 7, "roles": 3, "approved_drafts": 2,
                       "followups_due": 1, "messages_flagged": 1}
    for heading in ("## Headline", "## Profile Audit", "## Recruiter Radar", "## Follow-ups Due Today", "## Scam Check"):
        assert heading in md
    assert "Nothing was sent." in md


def test_weekly_holds_drafts_with_invented_numbers():
    r = load("recruited.py")
    cfg = {"feed": "feed.json", "proof_file": "proof.txt", "keywords": ["Kubernetes", "Python"]}
    md, summary = r.weekly(cfg, EXAMPLES, today=TODAY, model_fn=lambda p: "I cut costs by 80% at 9 firms.")
    assert summary["approved_drafts"] == 0
    assert "numbers not found in your proof or the role: 80, 9" in md


def test_weekly_feed_without_proof_and_quiet_days(tmp_path):
    r = load("recruited.py")
    (tmp_path / "leads.json").write_text("[]")
    (tmp_path / "msgs").mkdir()
    (tmp_path / "msgs" / "ok.txt").write_text("Hello, a real role at a real company.")
    cfg = {"feed": str(EXAMPLES / "feed.json"), "keywords": ["Kubernetes"], "leads_file": "leads.json",
           "messages_dir": "msgs"}
    md, summary = r.weekly(cfg, tmp_path, provider="mock", today=TODAY)
    assert "- None today." in md and "No warning signs" in md
    assert summary["followups_due"] == 0 and summary["messages_flagged"] == 0


def test_weekly_with_nothing_configured_uses_real_today():
    md, summary = load("recruited.py").weekly({}, EXAMPLES)
    assert "Nothing configured yet" in md and summary == {}
    assert dt.date.today().isoformat() in md


def test_doctor_reports_each_check(tmp_path):
    r = load("recruited.py")
    lines, ok = r.doctor(env={"OPENROUTER_API_KEY": "x"})
    assert lines[1].startswith("[ok]") and lines[2].startswith("[ok]")
    (tmp_path / ".gitignore").write_text("")
    lines, ok = r.doctor(env={}, base=tmp_path)
    assert ok is False and sum(l.startswith("[!!]") for l in lines) == 3


def test_doctor_uses_os_environ_by_default(monkeypatch):
    monkeypatch.setenv("OLLAMA_MODEL", "llama3.2")
    lines, _ = load("recruited.py").doctor()
    assert lines[1].startswith("[ok]")


def test_main_weekly_writes_digest(tmp_path):
    r = load("recruited.py")
    code = r.main(["weekly", "--config", str(EXAMPLES / "flywheel.example.json"), "--base", str(EXAMPLES),
                   "--provider", "mock", "--today", "2027-01-07", "--out", str(tmp_path)])
    assert code == 0
    assert json.loads((tmp_path / "weekly-summary.json").read_text())["roles"] == 3
    assert (tmp_path / "weekly-digest.md").read_text().startswith("# Flywheel Digest, 2027-01-07")


def test_main_weekly_defaults_to_today(tmp_path):
    cfg = tmp_path / "c.json"; cfg.write_text("{}")
    assert load("recruited.py").main(["weekly", "--config", str(cfg), "--out", str(tmp_path)]) == 0


@pytest.mark.parametrize("env,code", [({"OPENROUTER_API_KEY": "x"}, None), ({}, None)])
def test_main_doctor(monkeypatch, capsys, env, code):
    r = load("recruited.py")
    for k in ("OPENROUTER_API_KEY", "GEMINI_API_KEY", "ANTHROPIC_API_KEY", "OLLAMA_MODEL"):
        monkeypatch.delenv(k, raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    result = r.main(["doctor"])
    assert result == (0 if env and r.sys.version_info >= (3, 12) else 1)
    assert "Default provider" in capsys.readouterr().out


def test_market_scan_feeds_headline_lint():
    scan = load("01_positioning/market_scan.py").scan(
        [p.read_text() for p in sorted((EXAMPLES / "jds").glob("*.txt"))])
    must = [r["skill"] for r in scan["skills"] if r["bucket"] == "must-have"]
    lint = load("04_signal/headline_lint.py").lint(CFG["headline"], must)
    assert must[:2] == ["AWS", "Kubernetes"] and lint["problems"] == []


def test_case_study_writer_feeds_number_guard():
    cs = load("05_proof/case_study_writer.py").run("notes with 3 hours saved", provider="mock")
    assert load("05_proof/fact_guard.py").check_case_study(cs, "3 hours")["ok"] is True


def test_guarded_agent_reads_examples_with_scripted_model():
    g = load("02_claude/guarded_agent.py")
    replies = iter(['{"tool": "search", "args": {"term": "Terraform"}}', '{"final": "Use the Terraform proof."}'])
    out = g.run_agent("Find Terraform proof", EXAMPLES, model_fn=lambda p: next(replies))
    assert "proof.txt" in out["log"][0]["result"] and out["stopped"] == "final"


def test_band_anchor_feeds_offer_score():
    anchor = load("08_offer/band.py").band([{"low": 90, "high": 120}] * 3)["anchor"]
    rows = load("08_offer/offer_score.py").score({"Anchor": {"base": anchor}, "Offer": {"base": 100}})
    assert rows[0]["offer"] == "Anchor"
