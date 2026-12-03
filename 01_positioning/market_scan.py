"""Chapter 1 automation: Market Scan.

Counts how many job descriptions mention each skill, buckets the skills the
way the manual method does (must-have, differentiator, noise) and, if you pass
your resume, lists the must-haves your resume never mentions. No model needed.
"""
import argparse
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from textutil import mentions

DEFAULT_SKILLS = (
    "Python", "SQL", "Java", "Go", "Rust", "TypeScript", "JavaScript", "React",
    "Kubernetes", "Docker", "Terraform", "AWS", "Azure", "GCP", "Kafka", "Spark",
    "dbt", "Airflow", "PostgreSQL", "Observability", "CI/CD", "Machine Learning",
    "LLM", "RAG", "Agents", "MLOps", "Pandas", "FastAPI", "Linux", "Security",
)
MUST_HAVE, DIFFERENTIATOR = 0.7, 0.3


def bucket(share):
    if share >= MUST_HAVE:
        return "must-have"
    if share >= DIFFERENTIATOR:
        return "differentiator"
    return "noise"


def scan(postings, skills=DEFAULT_SKILLS, resume=None):
    postings = [p for p in postings if p.strip()]
    if not postings:
        raise ValueError("No job descriptions to scan. Save at least one as a .txt file.")
    rows = []
    for skill in skills:
        count = sum(mentions(p, skill) for p in postings)
        if not count:
            continue
        share = count / len(postings)
        row = {"skill": skill, "count": count, "share": round(share, 2), "bucket": bucket(share)}
        if resume is not None:
            row["in_resume"] = mentions(resume, skill)
        rows.append(row)
    rows.sort(key=lambda r: (-r["count"], r["skill"].lower()))
    report = {"postings": len(postings), "skills": rows}
    if resume is not None:
        report["gaps"] = [r["skill"] for r in rows if r["bucket"] == "must-have" and not r["in_resume"]]
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description="Count repeating skills across job descriptions.")
    ap.add_argument("jd_dir", help="Folder of job descriptions saved as .txt files")
    ap.add_argument("--resume", help="Your resume as a .txt file, to list gaps")
    ap.add_argument("--skills", help="A .txt file with one skill per line (default: built-in list)")
    a = ap.parse_args(argv)
    postings = [p.read_text(encoding="utf-8") for p in sorted(pathlib.Path(a.jd_dir).glob("*.txt"))]
    skills = DEFAULT_SKILLS
    if a.skills:
        skills = [s.strip() for s in pathlib.Path(a.skills).read_text(encoding="utf-8").splitlines() if s.strip()]
    resume = pathlib.Path(a.resume).read_text(encoding="utf-8") if a.resume else None
    print(json.dumps(scan(postings, skills, resume), indent=2))


if __name__ == "__main__":
    main()
