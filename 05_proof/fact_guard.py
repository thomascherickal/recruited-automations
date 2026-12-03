"""Chapter 5 automation: the Number Guard.

Every number in a draft must also appear in your own notes. Anything else is
flagged as possibly invented, before a recruiter ever sees it. No model needed.
"""
import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from textutil import numbers_in


def check(draft, source):
    unsupported = sorted(numbers_in(draft) - numbers_in(source), key=lambda n: (len(n), n))
    return {"ok": not unsupported, "unsupported": unsupported}


def check_case_study(case_study, notes):
    """Accepts a CaseStudy model or a plain dict with the same fields."""
    data = case_study if isinstance(case_study, dict) else case_study.model_dump()
    parts = [str(data.get(k, "")) for k in ("title", "problem", "action", "result")]
    parts += [str(m) for m in data.get("metrics", [])]
    return check("\n".join(parts), notes)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Flag numbers in a draft that your notes do not contain.")
    ap.add_argument("draft", help="Draft text, or a case-study JSON file from case_study_writer.py")
    ap.add_argument("notes", help="Your own notes, the source of truth")
    a = ap.parse_args(argv)
    raw, notes = pathlib.Path(a.draft).read_text(encoding="utf-8"), pathlib.Path(a.notes).read_text(encoding="utf-8")
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError:
        parsed = None
    report = check_case_study(parsed, notes) if isinstance(parsed, dict) else check(raw, notes)
    print(json.dumps(report, indent=2))
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
