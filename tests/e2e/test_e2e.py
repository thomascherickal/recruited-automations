"""End-to-end tests: real subprocesses, exactly as a reader runs the tools from a terminal.

No keys, no network: every run uses the offline mock provider.
"""
import json
import os
import subprocess
import sys

import pytest

from conftest import EXAMPLES, ROOT

ENV = {**os.environ, "RECRUITED_PROVIDER": "mock", "PYTHONDONTWRITEBYTECODE": "1", "PYTHONUTF8": "1"}


def run(*args, cwd=ROOT):
    return subprocess.run([sys.executable, *map(str, args)], cwd=cwd, env=ENV,
                          capture_output=True, text=True, encoding="utf-8", timeout=120)


def test_flywheel_weekly_end_to_end(tmp_path):
    p = run("recruited.py", "weekly", "--config", EXAMPLES / "flywheel.example.json", "--base", EXAMPLES,
            "--today", "2027-01-07", "--out", tmp_path)
    assert p.returncode == 0, p.stderr
    digest = (tmp_path / "weekly-digest.md").read_text()
    assert "2 drafts approved" in digest and "high risk" in digest
    assert json.loads((tmp_path / "weekly-summary.json").read_text())["followups_due"] == 1


def test_doctor_end_to_end():
    p = run("recruited.py", "doctor")
    assert "Default provider: mock" in p.stdout


def test_positioning_to_headline_end_to_end():
    scan = run("01_positioning/market_scan.py", EXAMPLES / "jds", "--resume", EXAMPLES / "resume.txt")
    gaps = json.loads(scan.stdout)["gaps"]
    lint = run("04_signal/headline_lint.py", "Platform Engineer | Kubernetes | 25% lower cloud bill",
               "--keywords", *gaps)
    assert scan.returncode == 0 and lint.returncode == 0, lint.stdout


def test_guarded_agent_end_to_end(tmp_path):
    p = run("02_claude/guarded_agent.py", "Summarise my proof", "--root", EXAMPLES, "--log", tmp_path / "log.jsonl")
    assert p.returncode == 0 and json.loads(p.stdout)["final"] == "mock reply"
    assert (tmp_path / "log.jsonl").exists()


def test_radar_end_to_end(tmp_path):
    p = run("03_gemini/radar_pipeline.py", EXAMPLES / "feed.json", "--skills", "Kubernetes", "Python", "AWS",
            "--proof", EXAMPLES / "proof.txt", "--out", tmp_path)
    queue = json.loads((tmp_path / "radar-queue.json").read_text())
    assert p.returncode == 0 and len(queue) == 3


def test_case_study_then_number_guard_end_to_end(tmp_path):
    notes = tmp_path / "notes.txt"; notes.write_text("Saved 3 hours a week.")
    cs = run("05_proof/case_study_writer.py", notes)
    (tmp_path / "cs.json").write_text(cs.stdout)
    guard = run("05_proof/fact_guard.py", tmp_path / "cs.json", notes)
    assert cs.returncode == 0 and guard.returncode == 0


def test_discoverability_end_to_end(tmp_path):
    (tmp_path / "site.json").write_text(json.dumps({"name": "Ravi Kumar", "summary": "Data engineer.",
                                                    "pages": [{"title": "Case", "url": "https://e.x/c"}]}))
    (tmp_path / "profiles.json").write_text(json.dumps({"a": {"name": "Ravi Kumar"}, "b": {"name": "Ravi Kumar"}}))
    assert run("06_seo/llms_txt.py", tmp_path / "site.json", "--out", tmp_path / "llms.txt").returncode == 0
    assert run("06_seo/schema_builder.py", "--name", "Ravi Kumar", "--title", "Data Engineer",
               "--url", "https://e.x").stdout.startswith('<script type="application/ld+json">')
    ident = run("06_seo/identity_check.py", tmp_path / "profiles.json")
    assert ident.returncode == 1 and "title_missing" in ident.stdout
    assert run("06_seo/aeo_probe.py", "--name", "mock", "--question", "Who?").stdout.strip() == "mock mentioned 1 time(s)"


def test_outreach_end_to_end(tmp_path):
    triage = run("07_outreach/inbox_triage.py", EXAMPLES / "messages" / "02-suspicious.txt")
    scam = run("07_outreach/scam_check.py", EXAMPLES / "messages" / "02-suspicious.txt")
    follow = run("07_outreach/followups.py", EXAMPLES / "leads.json", "--today", "2027-01-07", "--ics", tmp_path / "f.ics")
    assert json.loads(triage.stdout)["keep"] is False
    assert scam.returncode == 1 and json.loads(scam.stdout)["risk"] == "high"
    assert follow.returncode == 0 and "BEGIN:VEVENT" in (tmp_path / "f.ics").read_text()


def test_offer_end_to_end(tmp_path):
    (tmp_path / "o.json").write_text(json.dumps({"A": {"base": 100, "equity_per_year": 40, "growth": 5},
                                                 "B": {"base": 120}}))
    (tmp_path / "s.json").write_text(json.dumps([{"low": 90, "high": 120}] * 3))
    assert run("08_offer/offer_compare.py", tmp_path / "o.json").returncode == 1  # growth is not a money field
    score = run("08_offer/offer_score.py", tmp_path / "o.json")
    band = run("08_offer/band.py", tmp_path / "s.json")
    assert score.returncode == 0 and score.stdout.startswith("A: score")
    assert json.loads(band.stdout)["anchor"] == 112


@pytest.mark.parametrize("script", ["01_positioning/extract_positioning.py", "04_signal/profile_audit.py"])
def test_model_scripts_end_to_end(script):
    p = run(script, EXAMPLES / "resume.txt")
    assert p.returncode == 0 and json.loads(p.stdout)
