"""Chapter 3: the Recruiter Radar's rule-based stages. No model is called here.

Scout    reads a job feed you saved (JSON list or RSS file) and removes duplicates.
Analyst  scores each role against your skills.
Reviewer checks every draft: no invented numbers, no banned phrases, a length cap.
"""
import json
import pathlib
import sys
import xml.etree.ElementTree as ET

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
from textutil import mentions, numbers_in

BANNED = ("i am passionate", "guaranteed", "dear sir/madam", "rockstar", "ninja")
MAX_WORDS = 120


def scout(feed_text):
    """Parse a JSON list or an RSS document into roles, dropping duplicates."""
    text = feed_text.strip()
    if text.startswith("["):
        items = json.loads(text)
    else:
        items = [{"title": i.findtext("title", ""), "url": i.findtext("link", ""),
                  "text": i.findtext("description", ""), "company": i.findtext("author", "")}
                 for i in ET.fromstring(text).iter("item")]
    seen, roles = set(), []
    for item in items:
        key = item.get("url") or f"{item.get('title', '')}|{item.get('company', '')}".lower()
        if key in seen:
            continue
        seen.add(key)
        roles.append({"title": item.get("title", ""), "company": item.get("company", ""),
                      "url": item.get("url", ""), "text": item.get("text", "")})
    return roles


def analyst(role, skills):
    """Share of your skills the role mentions, 0 to 100."""
    if not skills:
        return 0
    body = f"{role['title']} {role['text']}"
    return round(100 * sum(mentions(body, s) for s in skills) / len(skills))


def reviewer(draft, role, proof):
    problems = []
    allowed = numbers_in(proof) | numbers_in(role["text"]) | numbers_in(role["title"])
    invented = sorted(numbers_in(draft) - allowed)
    if invented:
        problems.append(f"numbers not found in your proof or the role: {', '.join(invented)}")
    low = draft.lower()
    problems += [f"banned phrase: {b}" for b in BANNED if b in low]
    if len(draft.split()) > MAX_WORDS:
        problems.append(f"longer than {MAX_WORDS} words")
    if not draft:
        problems.append("empty draft")
    return {"approved": not problems, "problems": problems}
