"""Functional tests: Chapter 6, the Identity Check and llms.txt."""
import json

import pytest

from conftest import load


# ---------- Chapter 6: Identity Check and llms.txt ----------

def test_identity_check_consistent():
    i = load("06_seo/identity_check.py")
    same = {"name": "Ravi Kumar", "title": "Data Engineer", "location": "Kochi"}
    r = i.check({"linkedin": same, "github": {**same, "name": "ravi  kumar"}})
    assert r == {"consistent": True, "score": 100, "mismatches": {}}


def test_identity_check_mismatch_and_missing():
    i = load("06_seo/identity_check.py")
    r = i.check({"linkedin": {"name": "R. Kumar", "title": "Data Engineer", "location": "Kochi"},
                 "site": {"name": "Ravi Kumar", "title": "Data Engineer"}})
    assert set(r["mismatches"]) == {"name", "location_missing"}
    assert r["mismatches"]["location_missing"] == ["site"] and r["score"] == 67


def test_identity_check_needs_two():
    with pytest.raises(ValueError):
        load("06_seo/identity_check.py").check({"only": {}})


def test_identity_check_cli(run_cli, tmp_path):
    p = tmp_path / "p.json"
    p.write_text(json.dumps({"a": {"name": "X"}, "b": {"name": "Y"}}))
    with pytest.raises(SystemExit) as stop:
        run_cli("06_seo/identity_check.py", p)
    assert stop.value.code == 1


def test_llms_txt_build():
    l = load("06_seo/llms_txt.py")
    text = l.build("Ravi Kumar", "Data engineer for healthcare.",
                   [{"title": "Case 1", "url": "https://e.x/1", "description": "pipelines"},
                    {"title": "About", "url": "https://e.x/about"}])
    assert text == ("# Ravi Kumar\n\n> Data engineer for healthcare.\n\n## Best Pages\n"
                    "- [Case 1](https://e.x/1): pipelines\n- [About](https://e.x/about)\n")
    with pytest.raises(ValueError):
        l.build(" ", "x", [])


def test_llms_txt_cli(run_cli, tmp_path):
    site = tmp_path / "site.json"
    site.write_text(json.dumps({"name": "R", "summary": "S"}))
    out = run_cli("06_seo/llms_txt.py", site, "--out", tmp_path / "llms.txt")
    assert "0 pages" in out and (tmp_path / "llms.txt").read_text().startswith("# R")
