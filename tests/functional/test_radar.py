"""Functional tests: Chapter 3, the Recruiter Radar."""
import json

from conftest import EXAMPLES, load


# ---------- Chapter 3: Recruiter Radar ----------

RSS = """<rss><channel>
<item><title>Platform Engineer</title><link>https://e.x/1</link><description>Kubernetes and Python</description><author>Acme</author></item>
<item><title>Platform Engineer</title><link>https://e.x/1</link><description>dup</description></item>
<item><title>Designer</title></item>
</channel></rss>"""


def test_scout_reads_rss_and_dedupes():
    r = load("03_gemini/radar_pipeline.py")
    roles = r.scout(RSS)
    assert [x["title"] for x in roles] == ["Platform Engineer", "Designer"]
    assert roles[0]["company"] == "Acme" and roles[1]["url"] == ""


def test_scout_reads_json_and_dedupes_without_url():
    r = load("03_gemini/radar_pipeline.py")
    feed = json.dumps([{"title": "A", "company": "X"}, {"title": "a", "company": "x"}, {"title": "B"}])
    assert [x["title"] for x in r.scout(feed)] == ["A", "B"]


def test_analyst_scores():
    r = load("03_gemini/radar_pipeline.py")
    role = {"title": "Platform Engineer", "text": "Kubernetes and Python"}
    assert r.analyst(role, ["Kubernetes", "Python", "Go", "Rust"]) == 50
    assert r.analyst(role, []) == 0


def test_reviewer_rules():
    r = load("03_gemini/radar_pipeline.py")
    role = {"title": "SRE", "text": "Team of 12"}
    assert r.reviewer("I cut costs by 25% for a team of 12.", role, "cut costs by 25%")["approved"] is True
    bad = r.reviewer("I am passionate and cut costs by 90%. " + "word " * 130, role, "cut costs by 25%")
    assert bad["approved"] is False
    assert any("90" in p for p in bad["problems"])
    assert "banned phrase: i am passionate" in bad["problems"]
    assert any("longer than" in p for p in bad["problems"])
    assert r.reviewer("", role, "")["problems"] == ["empty draft"]


def test_writer_uses_model_fn():
    r = load("03_gemini/radar_pipeline.py")
    seen = []
    draft = r.writer({"title": "SRE", "company": "X", "text": "t"}, "proof",
                     model_fn=lambda p: seen.append(p) or "  draft  ")
    assert draft == "draft" and "PROOF:\nproof" in seen[0]


def test_writer_default_uses_llm(monkeypatch):
    r = load("03_gemini/radar_pipeline.py")
    assert r.writer({"title": "SRE", "company": "X", "text": "t"}, "p", provider="mock") == "mock reply"


def test_run_radar_threshold_and_queue(tmp_path):
    r = load("03_gemini/radar_pipeline.py")
    results = r.run_radar((EXAMPLES / "feed.json").read_text(), ["Kubernetes", "Python", "AWS"],
                          "cut the bill by 25%", threshold=50, model_fn=lambda p: "I cut the bill by 25%.")
    assert [x["title"] for x in results] == ["Senior Platform Engineer", "Cloud Cost Engineer", "Frontend Developer"]
    assert results[0]["approved"] and not results[2]["approved"] and results[2]["draft"] == ""
    path = r.write_queue(results, tmp_path / "q")
    assert json.loads(path.read_text())[0]["score"] == 100


def test_radar_cli(run_cli, tmp_path):
    out = run_cli("03_gemini/radar_pipeline.py", EXAMPLES / "feed.json", "--skills", "Kubernetes", "Python",
                  "--proof", EXAMPLES / "proof.txt", "--provider", "mock", "--out", tmp_path)
    assert "3 roles, 2 drafts approved" in out and (tmp_path / "radar-queue.json").exists()
