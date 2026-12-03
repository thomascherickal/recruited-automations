"""Chapter 4 automation: the Headline Linter. Plain rules, no model.

Checks the things recruiter search actually sees: the 220-character editor
limit, your keywords inside the first 60 characters, adjectives nobody
searches for, and whether any proof (a number) appears at all.
"""
import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from textutil import mentions, numbers_in

LIMIT, VISIBLE = 220, 60
BANNED = ("passionate", "guru", "ninja", "rockstar", "results-driven", "lifelong learner",
          "enthusiast", "hardworking", "team player", "problem solver", "seeking new opportunities")


def lint(headline, keywords=()):
    headline = " ".join(headline.split())
    if not headline:
        raise ValueError("headline is empty")
    problems = []
    if len(headline) > LIMIT:
        problems.append(f"{len(headline)} characters; the editor stops at {LIMIT}")
    if keywords and not any(mentions(headline[:VISIBLE], k) for k in keywords):
        problems.append(f"none of your keywords appear in the first {VISIBLE} characters")
    problems += [f"adjective or cliché nobody searches for: {b}" for b in BANNED if mentions(headline, b)]
    if not numbers_in(headline):
        problems.append("no proof: add a number, such as a result or a scale")
    return {"headline": headline, "length": len(headline), "score": max(0, 100 - 20 * len(problems)),
            "problems": problems}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Lint a LinkedIn headline for recruiter search.")
    ap.add_argument("headline")
    ap.add_argument("--keywords", nargs="*", default=[])
    a = ap.parse_args(argv)
    report = lint(a.headline, a.keywords)
    print(json.dumps(report, indent=2))
    return 0 if not report["problems"] else 1


if __name__ == "__main__":
    sys.exit(main())
