"""Functional tests: textutil and Chapter 1, the Market Scan."""
import json

import pytest

from conftest import EXAMPLES, load
import textutil


# ---------- textutil ----------

@pytest.mark.parametrize("text,term,expected", [
    ("We use Python daily", "python", True),
    ("Pythonic code", "Python", False),
    ("C++ and C# both", "C++", True),
    ("C++ and C# both", "C#", True),
    ("Node.js services", "Node.js", True),
    ("Go, Rust", "Go", True),
    ("Google Cloud", "Go", False),
])
def test_mentions(text, term, expected):
    assert textutil.mentions(text, term) is expected


def test_numbers_in_normalises():
    assert textutil.numbers_in("Cut 25% of 1,200 runs in 3.50 hours, v2 build") == {"25", "1200", "3.5"}
    assert textutil.numbers_in("from 6.0 to 9") == {"6", "9"}
    assert textutil.numbers_in("no digits") == set()


# ---------- Chapter 1: Market Scan ----------

def test_market_scan_buckets_and_gaps():
    m = load("01_positioning/market_scan.py")
    posts = ["Python Kubernetes AWS"] * 7 + ["Python Terraform"] * 3
    report = m.scan(posts, ["Python", "Kubernetes", "Terraform", "Rust"], resume="I write Python")
    rows = {r["skill"]: r for r in report["skills"]}
    assert report["postings"] == 10
    assert rows["Python"]["bucket"] == "must-have" and rows["Python"]["in_resume"] is True
    assert rows["Kubernetes"]["bucket"] == "must-have" and rows["Kubernetes"]["in_resume"] is False
    assert rows["Terraform"]["bucket"] == "differentiator"
    assert "Rust" not in rows
    assert report["gaps"] == ["Kubernetes"]
    assert [r["skill"] for r in report["skills"]] == ["Python", "Kubernetes", "Terraform"]


def test_market_scan_noise_bucket_and_no_resume():
    m = load("01_positioning/market_scan.py")
    report = m.scan(["Rust"] + ["Python"] * 9, ["Rust", "Python"])
    assert {r["skill"]: r["bucket"] for r in report["skills"]} == {"Python": "must-have", "Rust": "noise"}
    assert "gaps" not in report and "in_resume" not in report["skills"][0]


def test_market_scan_rejects_empty():
    m = load("01_positioning/market_scan.py")
    with pytest.raises(ValueError):
        m.scan(["  ", ""])


def test_market_scan_cli(run_cli):
    out = json.loads(run_cli("01_positioning/market_scan.py", EXAMPLES / "jds", "--resume", EXAMPLES / "resume.txt"))
    assert out["postings"] == 3 and "Kubernetes" in out["gaps"]


def test_market_scan_cli_custom_skills(run_cli, tmp_path):
    (tmp_path / "skills.txt").write_text("Kubernetes\n\nTerraform\n")
    out = json.loads(run_cli("01_positioning/market_scan.py", EXAMPLES / "jds", "--skills", tmp_path / "skills.txt"))
    assert [r["skill"] for r in out["skills"]] == ["Kubernetes", "Terraform"]
