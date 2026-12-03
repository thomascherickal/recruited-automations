"""Chapter 1: turn a resume into a positioning statement."""
import argparse, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import llm
from schemas import Positioning

PROMPT = (pathlib.Path(__file__).resolve().parent.parent / "prompts" / "positioning.md").read_text(encoding="utf-8")


def run(resume_text, provider=None):
    return llm.call_json(f"{PROMPT}\n\nRESUME:\n{resume_text}", Positioning, provider=provider)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("resume")
    ap.add_argument("--provider")
    a = ap.parse_args()
    print(run(pathlib.Path(a.resume).read_text(encoding="utf-8"), a.provider).model_dump_json(indent=2))
