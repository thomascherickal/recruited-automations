"""End-to-end tests: the Flywheel Run and Chapters 1 to 3, as real subprocesses."""
import json

from conftest import EXAMPLES
from e2e_helpers import run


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
