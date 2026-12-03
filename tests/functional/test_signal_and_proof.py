"""Functional tests: Chapter 4, the Headline Linter, and Chapter 5, the Number Guard."""
import json

import pytest

from conftest import load


# ---------- Chapter 4: Headline Linter ----------

def test_headline_lint_clean():
    h = load("04_signal/headline_lint.py")
    r = h.lint("Platform Engineer | Kubernetes | Cut cloud spend 25%", ["kubernetes"])
    assert r == {**r, "score": 100, "problems": []}


def test_headline_lint_problems():
    h = load("04_signal/headline_lint.py")
    long_head = "Passionate team player " + "x" * 220 + " Kubernetes"
    r = h.lint(long_head, ["Kubernetes"])
    assert r["score"] == 0 and len(r["problems"]) == 5
    assert h.lint("Engineer", [])["problems"] == ["no proof: add a number, such as a result or a scale"]


def test_headline_lint_rejects_empty():
    with pytest.raises(ValueError):
        load("04_signal/headline_lint.py").lint("   ")


def test_headline_lint_cli(run_cli):
    with pytest.raises(SystemExit) as ok:
        run_cli("04_signal/headline_lint.py", "SRE | Kubernetes | 99.9% uptime", "--keywords", "Kubernetes")
    with pytest.raises(SystemExit) as bad:
        run_cli("04_signal/headline_lint.py", "Ninja")
    assert (ok.value.code, bad.value.code) == (0, 1)


# ---------- Chapter 5: Number Guard ----------

def test_fact_guard_check():
    f = load("05_proof/fact_guard.py")
    assert f.check("Saved 3 hours, 40% faster", "about 3 hours, 40 percent") == {"ok": True, "unsupported": []}
    assert f.check("98% of 2,400 invoices", "a few invoices") == {"ok": False, "unsupported": ["98", "2400"]}


def test_fact_guard_case_study_model_and_dict():
    f = load("05_proof/fact_guard.py")
    from schemas import CaseStudy
    cs = CaseStudy(title="Clinic tool", problem="1 hour a day", action="pandas", result="minutes",
                   metrics=["caught 300 clashes"])
    assert f.check_case_study(cs, "1 hour")["unsupported"] == ["300"]
    assert f.check_case_study({"title": "x"}, "")["ok"] is True


def test_fact_guard_cli_text_and_json(run_cli, tmp_path):
    notes = tmp_path / "notes.txt"; notes.write_text("cut 3 hours")
    draft = tmp_path / "draft.txt"; draft.write_text("cut 30 hours")
    cs = tmp_path / "cs.json"; cs.write_text(json.dumps({"title": "t", "result": "cut 3 hours"}))
    arr = tmp_path / "arr.json"; arr.write_text("[1, 2]")
    with pytest.raises(SystemExit) as bad:
        run_cli("05_proof/fact_guard.py", draft, notes)
    with pytest.raises(SystemExit) as good:
        run_cli("05_proof/fact_guard.py", cs, notes)
    with pytest.raises(SystemExit) as listy:
        run_cli("05_proof/fact_guard.py", arr, notes)
    assert (bad.value.code, good.value.code, listy.value.code) == (1, 0, 1)
