"""Functional tests: Chapter 8, the Band and the Offer Score."""
import json

import pytest

from conftest import load


# ---------- Chapter 8: Band and Offer Score ----------

def test_band():
    b = load("08_offer/band.py")
    r = b.band([{"source": "a", "low": 90, "high": 110}, {"source": "b", "low": 100, "high": 120},
                {"source": "c", "low": 95, "high": 125}])
    assert r == {"low": 95, "high": 120, "anchor": 114, "sources": 3, "warnings": []}


def test_band_warnings_and_errors():
    b = load("08_offer/band.py")
    r = b.band([{"low": 10, "high": 50}])
    assert len(r["warnings"]) == 2
    with pytest.raises(ValueError):
        b.band([])
    with pytest.raises(ValueError, match="low is above high"):
        b.band([{"source": "x", "low": 5, "high": 1}])


def test_band_cli(run_cli, tmp_path):
    p = tmp_path / "s.json"; p.write_text(json.dumps([{"low": 1, "high": 2}]))
    assert json.loads(run_cli("08_offer/band.py", p))["high"] == 2


def test_offer_score_weighs_money_and_quality():
    o = load("08_offer/offer_score.py")
    rows = o.score({"A": {"base": 100000, "equity_per_year": 40000, "growth": 5, "manager": 5, "stability": 4},
                    "B": {"base": 130000, "growth": 2, "manager": 2, "stability": 3}})
    assert [r["offer"] for r in rows] == ["A", "B"]
    assert rows[0]["money"] == 120000 and rows[0]["quality"] == pytest.approx(14 / 3)
    money_only = o.score({"A": {"base": 1}, "B": {"base": 2}}, money_weight=1)
    assert money_only[0]["offer"] == "B" and money_only[0]["score"] == 100


def test_offer_score_validation():
    o = load("08_offer/offer_score.py")
    with pytest.raises(ValueError):
        o.score({"A": {"base": 1}}, equity_discount=2)
    with pytest.raises(ValueError):
        o.score({"A": {"base": 1}}, money_weight=-1)
    with pytest.raises(ValueError, match="1 to 5"):
        o.score({"A": {"base": 1, "growth": 9}})
    assert o.score({"A": {}})[0]["score"] == 18.0


def test_offer_score_cli(run_cli, tmp_path):
    p = tmp_path / "o.json"; p.write_text(json.dumps({"A": {"base": 100}}))
    assert "A: score" in run_cli("08_offer/offer_score.py", p, "--equity-discount", "0.3")
