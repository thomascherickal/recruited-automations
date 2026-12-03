"""Integration tests: chapter tools feeding each other."""
import json

from conftest import EXAMPLES, load

CFG = json.loads((EXAMPLES / "flywheel.example.json").read_text())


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
