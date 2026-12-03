"""What differs between the dark and KDP editions, and the colour maths that repairs your own colours."""
import colorsys

from palette import DARK_PAGE, FILLS, PAPER, ROLES, RULES, TEXT_TARGET, colour_map, contrast

DARK_HIGHLIGHTS = {"yellow": "darkYellow", "green": "darkGreen", "cyan": "darkCyan", "magenta": "darkMagenta",
                   "blue": "darkBlue", "red": "darkRed", "lightGray": "darkGray", "white": "black"}


def _hls(hex_colour):
    return colorsys.rgb_to_hls(*(int(hex_colour[i:i + 2], 16) / 255 for i in (0, 2, 4)))


def _hex(h, l, s):
    return "".join(f"{round(c * 255):02X}" for c in colorsys.hls_to_rgb(h, l, s))


def shift_until(hex_colour, ok, step):
    """Move a colour's lightness by `step` (keeping hue) until `ok(colour)` is true."""
    hex_colour = hex_colour.upper()
    if ok(hex_colour):
        return hex_colour
    h, l, s = _hls(hex_colour)
    while 0 < l < 1 or (l == 0 and step > 0) or (l == 1 and step < 0):
        l = min(1.0, max(0.0, l + step))
        cand = _hex(h, l, s)
        if ok(cand):
            return cand
        if l in (0.0, 1.0):
            break
    return "FFFFFF" if step > 0 else "000000"


class Edition:
    """Everything that differs between the dark and KDP editions."""

    def __init__(self, name):
        self.name = name
        self.text = colour_map(ROLES, name)
        self.rules = colour_map(RULES, name)
        self.fills = {k: v for k, v in colour_map(FILLS, name).items() if v}
        if name == "dark":
            self.page, self.auto_text = DARK_PAGE, ROLES["body text"][1]
            self.fix_text = lambda c, t=TEXT_TARGET: shift_until(c, lambda x: contrast(x, DARK_PAGE) >= t, 0.02)
            self.fix_fill = lambda c: shift_until(c, lambda x: contrast(self.auto_text, x) >= TEXT_TARGET, -0.02)
            self.highlights = DARK_HIGHLIGHTS
        else:
            self.page, self.auto_text = None, None
            self.fix_text = lambda c, t=TEXT_TARGET: shift_until(c, lambda x: contrast(x, PAPER) >= t, -0.02)
            self.fix_fill = lambda c: shift_until(c, lambda x: contrast("000000", x) >= TEXT_TARGET, 0.02)
            self.highlights = {}


class Report:
    def __init__(self, edition):
        self.edition = edition
        self.mapped = 0
        self.repaired = {}

    def note(self, old, new, kind, known):
        if known:
            self.mapped += 1
        else:
            self.repaired[f"{kind} {old}"] = new
