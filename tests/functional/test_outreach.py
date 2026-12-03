"""Functional tests: Chapter 7, Follow-ups and the Scam Check."""
import datetime as dt
import json

import pytest

from conftest import EXAMPLES, load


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
