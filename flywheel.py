"""The Flywheel Run's stages: each turns one part of the Inbound Flywheel and returns digest lines.

recruited.py runs them in order. A stage that is not configured returns nothing, so it is skipped.
"""
import datetime as dt
import importlib.util
import json
import pathlib

ROOT = pathlib.Path(__file__).resolve().parent


def load(rel):
    """Import a chapter script by path (the folder names start with digits)."""
    path = ROOT / rel
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _read(base, rel):
    return (base / rel).read_text(encoding="utf-8")


def headline(cfg, base, summary, run):
    r = load("04_signal/headline_lint.py").lint(cfg["headline"], cfg.get("keywords", []))
    summary["headline_score"] = r["score"]
    return ["## Headline", f"Score {r['score']}/100."] + [f"- {p}" for p in r["problems"]]


def profile(cfg, base, summary, run):
    audit = load("04_signal/profile_audit.py").run(_read(base, cfg["profile_file"]), provider=run["provider"])
    summary["profile_score"] = audit.score
    return ["## Profile Audit", f"Score {audit.score}/100."] + [
        f"- {i} -> {f}" for i, f in zip(audit.issues, audit.fixes)]


def radar(cfg, base, summary, run):
    proof = _read(base, cfg["proof_file"]) if cfg.get("proof_file") else ""
    results = load("03_gemini/radar_pipeline.py").run_radar(
        _read(base, cfg["feed"]), cfg.get("keywords", []), proof, cfg.get("threshold", 40),
        run["provider"], run["model_fn"])
    guard = load("05_proof/fact_guard.py")
    for r in results:
        if r["draft"]:
            r["number_guard"] = guard.check(r["draft"], proof)
    summary["roles"] = len(results)
    summary["approved_drafts"] = sum(r["approved"] for r in results)
    md = ["## Recruiter Radar", f"{len(results)} roles scored, {summary['approved_drafts']} drafts approved."]
    for r in results:
        mark = "approved" if r["approved"] else "held: " + "; ".join(r["problems"])
        md += [f"- **{r['title']}** at {r['company']} (score {r['score']}) - {mark}"]
        md += [f"  > {r['draft']}"] if r["approved"] else []
    return md


def followups(cfg, base, summary, run):
    items = load("07_outreach/followups.py").due(json.loads(_read(base, cfg["leads_file"])), run["today"])
    summary["followups_due"] = sum(1 for i in items if i["script"])
    lines = [f"- {i['name']} ({i['company']}): day {i['day']}, " +
             (f"use script {i['script']}" if i["script"] else i["note"]) for i in items]
    return ["## Follow-ups Due Today"] + (lines or ["- None today."])


def scams(cfg, base, summary, run):
    scam = load("07_outreach/scam_check.py")
    flagged = []
    for f in sorted((base / cfg["messages_dir"]).glob("*.txt")):
        r = scam.check(f.read_text(encoding="utf-8"))
        if r["risk"] != "low":
            flagged.append(f"- {f.name}: {r['risk']} risk ({', '.join(r['flags'])})")
    summary["messages_flagged"] = len(flagged)
    return ["## Scam Check"] + (flagged or ["- No warning signs in saved messages."])


# (config key that switches the stage on, stage function), in digest order
STAGES = (("headline", headline), ("profile_file", profile), ("feed", radar),
          ("leads_file", followups), ("messages_dir", scams))


def weekly(cfg, base, provider=None, today=None, model_fn=None):
    """Run every configured stage. Returns (markdown, summary). Missing stages are skipped, not failed."""
    run = {"provider": provider, "today": today or dt.date.today(), "model_fn": model_fn}
    md = [f"# Flywheel Digest, {run['today'].isoformat()}", "",
          "Everything below is a draft or a reminder. Nothing was sent.", ""]
    summary = {}
    for key, stage in STAGES:
        if cfg.get(key):
            md += stage(cfg, base, summary, run) + [""]
    if len(md) == 4:
        md += ["Nothing configured yet. See `examples/flywheel.example.json`.", ""]
    return "\n".join(md), summary
