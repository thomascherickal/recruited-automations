"""Chapter 3 automation: the Recruiter Radar, four stages, any provider.

Scout    reads a job feed you saved (JSON list or RSS file) and removes duplicates.
Analyst  scores each role against your skills. Plain code, no model.
Writer   drafts a short pitch for each role above the threshold, through llm.call().
Reviewer checks every draft with rules before it reaches your queue:
         no numbers that are not in your proof or the role, no banned phrases,
         a length cap. Nothing is ever sent. Approved drafts wait for you.

Scout, Analyst and Reviewer are plain code in radar_stages.py, next to this file.
"""
import argparse
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(HERE))
import llm
from radar_stages import BANNED, MAX_WORDS, analyst, reviewer, scout  # noqa: F401


def writer(role, proof, provider=None, model_fn=None):
    prompt = (
        "Write a pitch of at most 80 words to the recruiter for this role. Lead with the single "
        "closest piece of proof. Use only facts from PROOF and ROLE. Do not invent numbers.\n\n"
        f"ROLE: {role['title']} at {role['company']}\n{role['text']}\n\nPROOF:\n{proof}"
    )
    return (model_fn or (lambda p: llm.call(p, provider=provider)))(prompt).strip()


def run_radar(feed_text, skills, proof, threshold=40, provider=None, model_fn=None):
    results = []
    for role in scout(feed_text):
        score = analyst(role, skills)
        row = {"title": role["title"], "company": role["company"], "url": role["url"], "score": score}
        if score >= threshold:
            row["draft"] = writer(role, proof, provider, model_fn)
            row.update(reviewer(row["draft"], role, proof))
        else:
            row.update(draft="", approved=False, problems=[f"score {score} is below {threshold}"])
        results.append(row)
    results.sort(key=lambda r: -r["score"])
    return results


def write_queue(results, out_dir):
    out = pathlib.Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)
    path = out / "radar-queue.json"
    path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    return path


def main(argv=None):
    ap = argparse.ArgumentParser(description="Scout, score, draft and review roles from a saved feed.")
    ap.add_argument("feed", help="A saved job feed: JSON list or RSS file")
    ap.add_argument("--skills", nargs="+", required=True)
    ap.add_argument("--proof", required=True, help="A .txt file with your proof points")
    ap.add_argument("--threshold", type=int, default=40)
    ap.add_argument("--provider")
    ap.add_argument("--out", default="drafts")
    a = ap.parse_args(argv)
    results = run_radar(pathlib.Path(a.feed).read_text(encoding="utf-8"), a.skills, pathlib.Path(a.proof).read_text(encoding="utf-8"),
                        a.threshold, a.provider)
    path = write_queue(results, a.out)
    approved = sum(r["approved"] for r in results)
    print(f"{len(results)} roles, {approved} drafts approved for your review: {path}")


if __name__ == "__main__":
    main()
