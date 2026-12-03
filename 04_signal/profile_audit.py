"""Chapter 4: audit profile text for recruiter search."""
import argparse, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import llm
from schemas import ProfileAudit

PROMPT = (pathlib.Path(__file__).resolve().parent.parent / "prompts" / "profile_audit.md").read_text(encoding="utf-8")


def run(profile_text, provider=None):
    return llm.call_json(f"{PROMPT}\n\nPROFILE:\n{profile_text}", ProfileAudit, provider=provider)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("profile"); ap.add_argument("--provider")
    a = ap.parse_args()
    print(run(pathlib.Path(a.profile).read_text(encoding="utf-8"), a.provider).model_dump_json(indent=2))
