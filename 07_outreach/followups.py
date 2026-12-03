"""Chapter 7 automation: the Follow-up Scheduler.

Reads your leads, works out which follow-up is due today (day 3, 7 or 14,
matching scripts 10, 11 and 12), and can export the reminders as a calendar
file. It schedules and reminds. It never sends anything.
"""
import argparse
import datetime as dt
import json
import pathlib

CADENCE = {3: 10, 7: 11, 14: 12}  # days since contact -> reply script number


def due(leads, today):
    items = []
    for lead in leads:
        if lead.get("replied"):
            continue
        days = (today - dt.date.fromisoformat(lead["contacted"])).days
        if days in CADENCE:
            items.append({"name": lead["name"], "company": lead.get("company", ""), "day": days,
                          "script": CADENCE[days]})
        elif days > max(CADENCE):
            items.append({"name": lead["name"], "company": lead.get("company", ""), "day": days,
                          "script": None, "note": "cadence finished; close the loop"})
    return items


def to_ics(items, today):
    stamp = today.strftime("%Y%m%d")
    events = []
    for i, item in enumerate(items):
        if item["script"] is None:
            continue
        events += ["BEGIN:VEVENT", f"UID:recruited-{stamp}-{i}@recruited-automations",
                   f"DTSTAMP:{stamp}T000000Z", f"DTSTART;VALUE=DATE:{stamp}",
                   f"SUMMARY:Follow up with {item['name']} ({item['company']}) - script {item['script']}",
                   "END:VEVENT"]
    return "\r\n".join(["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//RECRUITED//followups//EN",
                        *events, "END:VCALENDAR"]) + "\r\n"


def main(argv=None):
    ap = argparse.ArgumentParser(description="List follow-ups due today, and optionally export them.")
    ap.add_argument("leads_json")
    ap.add_argument("--today", help="YYYY-MM-DD (default: today)")
    ap.add_argument("--ics", help="Write due follow-ups to this calendar file")
    a = ap.parse_args(argv)
    today = dt.date.fromisoformat(a.today) if a.today else dt.date.today()
    items = due(json.loads(pathlib.Path(a.leads_json).read_text(encoding="utf-8")), today)
    print(json.dumps(items, indent=2))
    if a.ics:
        pathlib.Path(a.ics).write_text(to_ics(items, today), encoding="utf-8", newline="")  # keep CRLF as is


if __name__ == "__main__":
    main()
