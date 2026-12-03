"""Chapter 6 scripts, called as functions and from the command line."""
import json

import pytest

from conftest import load


# ---------- Chapter 6 ----------

def test_schema_builder_jsonld():
    m = load("06_seo/schema_builder.py")
    ld = m.build_jsonld(name="Jane Doe", job_title="Data Engineer", url="https://example.com",
                        same_as=["https://github.com/jane"], knows_about=["Python", "dbt"])
    assert ld["@type"] == "Person" and ld["jobTitle"] == "Data Engineer"
    assert ld["sameAs"] == ["https://github.com/jane"] and ld["knowsAbout"] == ["Python", "dbt"]


def test_schema_builder_omits_empty_lists():
    m = load("06_seo/schema_builder.py")
    ld = m.build_jsonld("Jane", "Engineer", "https://example.com")
    assert "sameAs" not in ld and "knowsAbout" not in ld


def test_schema_builder_escapes_closing_tag():
    m = load("06_seo/schema_builder.py")
    tag = m.to_script_tag({"name": "x</script><b>"})
    assert tag.count("</script>") == 1 and "<\\/script>" in tag


def test_schema_builder_cli(run_cli):
    out = run_cli("06_seo/schema_builder.py", "--name", "Jane", "--title", "Engineer",
                  "--url", "https://example.com", "--same-as", "https://github.com/jane",
                  "--knows-about", "Python")
    body = out.split("\n", 1)[1].rsplit("</script>", 1)[0]
    ld = json.loads(body)
    assert ld["sameAs"] == ["https://github.com/jane"] and ld["knowsAbout"] == ["Python"]


def test_aeo_score_counts_mentions():
    m = load("06_seo/aeo_probe.py")
    assert m.score_answer("Jane Doe is a data engineer. JANE DOE writes.", "Jane Doe") == 2
    assert m.score_answer("Nobody here.", "Jane Doe") == 0


def test_aeo_score_rejects_empty_name():
    m = load("06_seo/aeo_probe.py")
    with pytest.raises(ValueError):
        m.score_answer("anything", "  ")


def test_aeo_probe_cli(run_cli):
    out = run_cli("06_seo/aeo_probe.py", "--name", "mock", "--question", "Who?", "--provider", "mock")
    assert out.strip() == "mock mentioned 1 time(s)"
