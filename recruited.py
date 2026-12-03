"""The Flywheel Run: one command that turns the whole Inbound Flywheel once.

    python recruited.py doctor                       # check your setup
    python recruited.py weekly --config data/flywheel.json

`weekly` lints your headline, audits your profile, runs the Recruiter Radar,
checks every draft with the Number Guard, lists follow-ups due today, scans
saved recruiter messages for scam signs and writes one Markdown digest for
you to review. It drafts and reminds. It never sends, posts or applies.
"""
import argparse
import datetime as dt
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import config  # noqa: E402
from flywheel import weekly  # noqa: E402,F401  (the stages live in flywheel.py)


def doctor(env=None, base=ROOT):
    env = os.environ if env is None else env
    checks = [
        ("Python 3.12 or newer", sys.version_info >= (3, 12)),
        ("A provider key or local model (OPENROUTER_API_KEY, GEMINI_API_KEY, ANTHROPIC_API_KEY or OLLAMA_MODEL)",
         any(env.get(k) for k in ("OPENROUTER_API_KEY", "GEMINI_API_KEY", "ANTHROPIC_API_KEY", "OLLAMA_MODEL"))),
        ("A data/ folder for your personal files", (base / "data").is_dir()),
        (".env is not tracked by Git", ".env" in (base / ".gitignore").read_text(encoding="utf-8")),
    ]
    lines = [f"[{'ok' if passed else '!!'}] {name}" for name, passed in checks]
    lines.append(f"Default provider: {config.default_provider()}")
    return lines, all(p for _, p in checks)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Turn the Inbound Flywheel once.")
    sub = ap.add_subparsers(dest="command", required=True)
    w = sub.add_parser("weekly", help="Run every configured stage and write a digest")
    w.add_argument("--config", default="data/flywheel.json")
    w.add_argument("--base", default=".", help="Folder that the paths inside the config are relative to")
    w.add_argument("--provider")
    w.add_argument("--out", default="drafts")
    w.add_argument("--today", help="YYYY-MM-DD, for testing")
    sub.add_parser("doctor", help="Check your setup")
    a = ap.parse_args(argv)
    if a.command == "doctor":
        lines, ok = doctor()
        print("\n".join(lines))
        return 0 if ok else 1
    md, summary = weekly(json.loads(pathlib.Path(a.config).read_text(encoding="utf-8")), pathlib.Path(a.base), a.provider,
                         dt.date.fromisoformat(a.today) if a.today else None)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "weekly-digest.md").write_text(md, encoding="utf-8")
    (out / "weekly-summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(f"Digest written to {out / 'weekly-digest.md'}: {json.dumps(summary)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
