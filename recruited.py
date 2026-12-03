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
import importlib.util
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import config  # noqa: E402


def load(rel):
    path = ROOT / rel
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _read(base, rel):
    return (base / rel).read_text()


def weekly(cfg, base, provider=None, today=None, model_fn=None):
    """Run every configured stage. Returns (markdown, summary). Missing stages are skipped, not failed."""
    today = today or dt.date.today()
    md = [f"# Flywheel Digest, {today.isoformat()}", "",
          "Everything below is a draft or a reminder. Nothing was sent.", ""]
    summary = {}

    if cfg.get("headline"):
        r = load("04_signal/headline_lint.py").lint(cfg["headline"], cfg.get("keywords", []))
        summary["headline_score"] = r["score"]
        md += ["## Headline", f"Score {r['score']}/100."] + [f"- {p}" for p in r["problems"]] + [""]

    if cfg.get("profile_file"):
        audit = load("04_signal/profile_audit.py").run(_read(base, cfg["profile_file"]), provider=provider)
        summary["profile_score"] = audit.score
        md += ["## Profile Audit", f"Score {audit.score}/100."]
        md += [f"- {i} -> {f}" for i, f in zip(audit.issues, audit.fixes)] + [""]

    if cfg.get("feed"):
        radar = load("03_gemini/radar_pipeline.py")
        proof = _read(base, cfg["proof_file"]) if cfg.get("proof_file") else ""
        results = radar.run_radar(_read(base, cfg["feed"]), cfg.get("keywords", []), proof,
                                  cfg.get("threshold", 40), provider, model_fn)
        guard = load("05_proof/fact_guard.py")
        for r in results:
            if r["draft"]:
                r["number_guard"] = guard.check(r["draft"], proof)
        summary["roles"] = len(results)
        summary["approved_drafts"] = sum(r["approved"] for r in results)
        md += ["## Recruiter Radar", f"{len(results)} roles scored, {summary['approved_drafts']} drafts approved."]
        for r in results:
            mark = "approved" if r["approved"] else "held: " + "; ".join(r["problems"])
            md += [f"- **{r['title']}** at {r['company']} (score {r['score']}) - {mark}"]
            if r["approved"]:
                md += [f"  > {r['draft']}"]
        md += [""]

    if cfg.get("leads_file"):
        items = load("07_outreach/followups.py").due(json.loads(_read(base, cfg["leads_file"])), today)
        summary["followups_due"] = sum(1 for i in items if i["script"])
        md += ["## Follow-ups Due Today"] + [
            f"- {i['name']} ({i['company']}): day {i['day']}, " +
            (f"use script {i['script']}" if i["script"] else i["note"]) for i in items] + (
            [] if items else ["- None today."]) + [""]

    if cfg.get("messages_dir"):
        scam = load("07_outreach/scam_check.py")
        flagged = []
        for f in sorted((base / cfg["messages_dir"]).glob("*.txt")):
            r = scam.check(f.read_text())
            if r["risk"] != "low":
                flagged.append(f"- {f.name}: {r['risk']} risk ({', '.join(r['flags'])})")
        summary["messages_flagged"] = len(flagged)
        md += ["## Scam Check"] + (flagged or ["- No warning signs in saved messages."]) + [""]

    if len(md) == 4:
        md += ["Nothing configured yet. See `examples/flywheel.example.json`.", ""]
    return "\n".join(md), summary


def doctor(env=None, base=ROOT):
    env = os.environ if env is None else env
    checks = [
        ("Python 3.12 or newer", sys.version_info >= (3, 12)),
        ("A provider key or local model (OPENROUTER_API_KEY, GEMINI_API_KEY, ANTHROPIC_API_KEY or OLLAMA_MODEL)",
         any(env.get(k) for k in ("OPENROUTER_API_KEY", "GEMINI_API_KEY", "ANTHROPIC_API_KEY", "OLLAMA_MODEL"))),
        ("A data/ folder for your personal files", (base / "data").is_dir()),
        (".env is not tracked by Git", ".env" in (base / ".gitignore").read_text()),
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
    md, summary = weekly(json.loads(pathlib.Path(a.config).read_text()), pathlib.Path(a.base), a.provider,
                         dt.date.fromisoformat(a.today) if a.today else None)
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / "weekly-digest.md").write_text(md)
    (out / "weekly-summary.json").write_text(json.dumps(summary, indent=2))
    print(f"Digest written to {out / 'weekly-digest.md'}: {json.dumps(summary)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
