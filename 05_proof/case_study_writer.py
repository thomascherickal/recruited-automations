"""Chapter 5: rough notes in, case study out."""
import argparse, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import llm
from schemas import CaseStudy

PROMPT = (pathlib.Path(__file__).resolve().parent.parent / "prompts" / "case_study.md").read_text(encoding="utf-8")


def run(notes, provider=None):
    return llm.call_json(f"{PROMPT}\n\nNOTES:\n{notes}", CaseStudy, provider=provider)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("notes"); ap.add_argument("--provider")
    a = ap.parse_args()
    print(run(pathlib.Path(a.notes).read_text(encoding="utf-8"), a.provider).model_dump_json(indent=2))
