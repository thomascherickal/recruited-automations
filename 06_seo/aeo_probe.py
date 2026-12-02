"""Chapter 6: ask an LLM who the best person is for your niche, count how often you appear."""
import argparse, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import llm


def score_answer(answer, name):
    name = name.strip()
    if not name:
        raise ValueError("name must not be empty")
    return answer.lower().count(name.lower())


def probe(name, question, provider=None):
    answer = llm.call(question, provider=provider)
    return score_answer(answer, name)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", required=True); ap.add_argument("--question", required=True)
    ap.add_argument("--provider")
    a = ap.parse_args()
    print(f"{a.name} mentioned {probe(a.name, a.question, a.provider)} time(s)")
