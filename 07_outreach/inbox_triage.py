"""Chapter 7: cheap rules first, the model second."""
import argparse, pathlib, sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import llm
from schemas import InboxVerdict

PROMPT = (pathlib.Path(__file__).resolve().parent.parent / "prompts" / "inbox.md").read_text(encoding="utf-8")
SPAM_MARKERS = ("dear candidate", "urgent requirement", "share your resume", "immediate joiner")


def is_obvious_spam(text):
    low = text.lower()
    return any(m in low for m in SPAM_MARKERS)


def triage(message, provider=None):
    if is_obvious_spam(message):
        return InboxVerdict(keep=False, reason="Matched a mass-mail marker.")
    return llm.call_json(f"{PROMPT}\n\nMESSAGE:\n{message}", InboxVerdict, provider=provider)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("message"); ap.add_argument("--provider")
    a = ap.parse_args()
    print(triage(pathlib.Path(a.message).read_text(encoding="utf-8"), a.provider).model_dump_json(indent=2))
