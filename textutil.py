"""Small text helpers shared by several chapter scripts. Pure Python, no model."""
import re

_NUMBER = re.compile(r"(?<![\w.])\d[\d,]*(?:\.\d+)?%?")


def mentions(text, term):
    """True if `term` appears in `text` as a whole word, case-insensitive.

    Handles terms with symbols, such as "C++", "C#" and "Node.js"."""
    pattern = r"(?<![\w+#.])" + re.escape(term.strip().lower()) + r"(?![\w+#])"
    return re.search(pattern, text.lower()) is not None


def numbers_in(text):
    """Every number in `text`, normalised: commas and % removed, trailing .0 dropped."""
    found = set()
    for raw in _NUMBER.findall(text):
        core = raw.rstrip("%").replace(",", "")
        if "." in core:
            core = core.rstrip("0").rstrip(".")
        found.add(core)
    return found
