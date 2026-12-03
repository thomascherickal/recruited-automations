"""Chapter 3: structured fit score with the Gemini API (default provider here is gemini)."""
import argparse, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import llm
from schemas import FitScore

PROMPT = (pathlib.Path(__file__).resolve().parent.parent / "prompts" / "fit.md").read_text(encoding="utf-8")


def run(resume, jd, provider="gemini"):
    return llm.call_json(f"{PROMPT}\n\nRESUME:\n{resume}\n\nJOB:\n{jd}", FitScore, provider=provider)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("resume"); ap.add_argument("jd"); ap.add_argument("--provider", default="gemini")
    a = ap.parse_args()
    print(run(pathlib.Path(a.resume).read_text(encoding="utf-8"), pathlib.Path(a.jd).read_text(encoding="utf-8"), a.provider).model_dump_json(indent=2))
