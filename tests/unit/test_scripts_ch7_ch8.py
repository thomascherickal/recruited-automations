"""Chapter 7 and 8 scripts, called as functions and from the command line."""
import json

import pytest

from conftest import load
from schemas import InboxVerdict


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
