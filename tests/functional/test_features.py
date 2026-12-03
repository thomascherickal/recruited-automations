"""Functional tests: every new feature does what its chapter says, through its public interface."""
import datetime as dt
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


# ---------- Chapter 2: Guarded Agent ----------

def scripted(*replies):
    replies = list(replies)
    prompts = []

    def model(prompt):
        prompts.append(prompt)
        return replies.pop(0)
    model.prompts = prompts
    return model


@pytest.fixture
def box(tmp_path):
    (tmp_path / "jd.txt").write_text("We need Kubernetes and Python.")
    (tmp_path / "notes").mkdir()
    (tmp_path / "notes" / "p.txt").write_text("Migrated services to Kubernetes.")
    return tmp_path


def test_agent_uses_tools_then_answers(box):
    g = load("02_claude/guarded_agent.py")
    model = scripted('{"tool": "list_files"}',
                     'Sure: {"tool": "read_file", "args": {"path": "jd.txt"}}',
                     '{"tool": "search", "args": {"term": "kubernetes"}}',
                     '{"final": "Pitch the Kubernetes migration."}')
    out = g.run_agent("Match my proof to the JD", box, model_fn=model, log_path=box / "log" / "a.jsonl")
    assert out["stopped"] == "final" and out["steps"] == 4
    assert out["final"] == "Pitch the Kubernetes migration."
    assert "We need Kubernetes" in model.prompts[2]
    assert '["jd.txt", "notes/p.txt"]' in model.prompts[3]
    lines = (box / "log" / "a.jsonl").read_text().splitlines()
    assert len(lines) == 4 and json.loads(lines[0])["tool"] == "list_files"


def test_agent_blocks_sandbox_escape_and_errors(box):
    g = load("02_claude/guarded_agent.py")
    out = g.run_agent("x", box, model_fn=scripted(
        '{"tool": "read_file", "args": {"path": "../../etc/passwd"}}',
        '{"tool": "read_file", "args": {"path": "notes"}}',
        '{"tool": "search", "args": {}}',
        "plain text answer"))
    results = [e.get("result", "") for e in out["log"]]
    assert results[0].startswith("DENIED") and "outside the sandbox" in results[0]
    assert results[1].startswith("ERROR") and results[2].startswith("ERROR")
    assert out["final"] == "plain text answer"


def test_agent_denies_tools_off_the_allowlist(box):
    g = load("02_claude/guarded_agent.py")
    out = g.run_agent("x", box, allowed=("list_files", "write_file"), model_fn=scripted(
        '{"tool": "read_file", "args": {"path": "jd.txt"}}',
        '{"tool": "write_file", "args": {"path": "x"}}',
        '{"final": "done"}'))
    assert out["log"][0]["result"].startswith("DENIED")
    assert out["log"][1]["result"].startswith("ERROR: unknown tool")


def test_agent_stops_at_step_cap(box):
    g = load("02_claude/guarded_agent.py")
    out = g.run_agent("x", box, max_steps=2, model_fn=scripted('{"tool": "list_files"}', '{"tool": "list_files"}'))
    assert out == {**out, "final": None, "stopped": "max_steps", "steps": 2}
    assert out["log"][-1]["stopped"] == "max_steps"


@pytest.mark.parametrize("reply,expected", [
    ('{"final": "a"}', {"final": "a"}),
    ('{"tool": "list_files"}', {"tool": "list_files"}),
    ('{"note": "no action"}', {"final": '{"note": "no action"}'}),
    ("{not json}", {"final": "{not json}"}),
    ("just words", {"final": "just words"}),
])
def test_parse_action(reply, expected):
    assert load("02_claude/guarded_agent.py").parse_action(reply) == expected


def test_agent_default_model_uses_llm(box, monkeypatch):
    g = load("02_claude/guarded_agent.py")
    monkeypatch.setenv("RECRUITED_PROVIDER", "mock")
    out = g.run_agent("x", box)
    assert out["final"] == "mock reply"


def test_agent_cli(run_cli, box, monkeypatch):
    monkeypatch.chdir(box)
    with pytest.raises(SystemExit) as stop:
        run_cli("02_claude/guarded_agent.py", "Summarise", "--root", box, "--provider", "mock",
                "--log", box / "agent.jsonl")
    assert stop.value.code == 0


def test_agent_cli_exit_code_on_step_cap(box, monkeypatch):
    g = load("02_claude/guarded_agent.py")
    monkeypatch.setattr(g.llm, "call", lambda *a, **k: '{"tool": "list_files"}')
    assert g.main(["x", "--root", str(box), "--max-steps", "1", "--log", str(box / "l.jsonl")]) == 1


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


# ---------- Chapter 7: Follow-ups and Scam Check ----------

LEADS = [
    {"name": "A", "company": "X", "contacted": "2027-01-04"},
    {"name": "B", "contacted": "2026-12-31"},
    {"name": "C", "company": "Z", "contacted": "2026-12-24"},
    {"name": "D", "company": "W", "contacted": "2026-12-01"},
    {"name": "E", "company": "V", "contacted": "2027-01-05"},
    {"name": "F", "company": "U", "contacted": "2027-01-04", "replied": True},
]


def test_followups_due():
    f = load("07_outreach/followups.py")
    items = f.due(LEADS, dt.date(2027, 1, 7))
    assert [(i["name"], i["day"], i["script"]) for i in items] == [
        ("A", 3, 10), ("B", 7, 11), ("C", 14, 12), ("D", 37, None)]
    assert items[1]["company"] == ""


def test_followups_ics():
    f = load("07_outreach/followups.py")
    ics = f.to_ics(f.due(LEADS, dt.date(2027, 1, 7)), dt.date(2027, 1, 7))
    assert ics.startswith("BEGIN:VCALENDAR\r\n") and ics.endswith("END:VCALENDAR\r\n")
    assert ics.count("BEGIN:VEVENT") == 3 and "script 12" in ics and "DTSTART;VALUE=DATE:20270107" in ics


def test_followups_cli(run_cli, tmp_path):
    leads = tmp_path / "l.json"; leads.write_text(json.dumps(LEADS))
    out = run_cli("07_outreach/followups.py", leads, "--today", "2027-01-07", "--ics", tmp_path / "f.ics")
    assert len(json.loads(out)) == 4 and (tmp_path / "f.ics").exists()


def test_followups_cli_defaults_to_today(run_cli, tmp_path):
    leads = tmp_path / "l.json"; leads.write_text("[]")
    assert json.loads(run_cli("07_outreach/followups.py", leads)) == []


@pytest.mark.parametrize("msg,risk,flags", [
    ("Saw your Kubernetes write-up. Can we talk next week?", "low", 0),
    ("Please pay a registration charge to proceed.", "medium", 1),
    ("Send your passport on WhatsApp within one hour.", "high", 3),
    ("Earn 5000 per day from home, no experience needed.", "medium", 1),
])
def test_scam_check(msg, risk, flags):
    r = load("07_outreach/scam_check.py").check(msg)
    assert r["risk"] == risk and len(r["flags"]) == flags


def test_scam_check_domain():
    s = load("07_outreach/scam_check.py")
    assert s.check("hello", "hr@example.com", "example.com")["risk"] == "low"
    assert s.check("hello", "hr@jobs.example.com", "example.com")["risk"] == "low"
    assert s.check("hello", "hr@example-careers.xyz", "example.com")["flags"] == ["email domain does not match the company"]


def test_scam_check_cli(run_cli):
    with pytest.raises(SystemExit) as stop:
        run_cli("07_outreach/scam_check.py", EXAMPLES / "messages" / "02-suspicious.txt",
                "--sender", "a@b.c", "--company-domain", "example.com")
    assert stop.value.code == 1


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
