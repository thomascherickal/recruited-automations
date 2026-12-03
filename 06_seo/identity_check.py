"""Chapter 6 automation: the Identity Check.

Machines match strings. If LinkedIn, GitHub and your site spell your name,
title or city differently, a machine may count several people. This compares
the fields you paste from each profile and lists every mismatch. No model.
"""
import argparse
import json
import pathlib
import sys

FIELDS = ("name", "title", "location")


def normalise(value):
    return " ".join(str(value).lower().replace(".", " ").split())


def check(profiles):
    if len(profiles) < 2:
        raise ValueError("Paste at least two profiles to compare.")
    mismatches = {}
    for field in FIELDS:
        values = {site: p[field] for site, p in profiles.items() if p.get(field)}
        missing = sorted(site for site, p in profiles.items() if not p.get(field))
        if len({normalise(v) for v in values.values()}) > 1:
            mismatches[field] = values
        if missing:
            mismatches.setdefault(f"{field}_missing", missing)
    checks = len(FIELDS) * 2
    return {"consistent": not mismatches, "score": round(100 * (checks - len(mismatches)) / checks),
            "mismatches": mismatches}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Compare name, title and location across your profiles.")
    ap.add_argument("profiles_json", help='{"linkedin": {"name": ..., "title": ..., "location": ...}, ...}')
    report = check(json.loads(pathlib.Path(ap.parse_args(argv).profiles_json).read_text(encoding="utf-8")))
    print(json.dumps(report, indent=2))
    return 0 if report["consistent"] else 1


if __name__ == "__main__":
    sys.exit(main())
