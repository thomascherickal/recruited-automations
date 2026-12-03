"""The RECRUITED colour system for all three editions, checked against WCAG 2.x contrast.

You edit the LIGHT edition. sync_editions.py derives the other two from it:
- DARK: near-black pages for screens, with a printable dark panel;
- KDP:  black ink on white paper for the paperback.

Targets: 7:1 (WCAG AAA) for every text colour; 3:1 (WCAG non-text) for table lines.
Light-mode text also passes 7:1 on white paper, so it prints well too.
"""

LIGHT_PAGE, DARK_PAGE, PAPER = "FBF8F1", "0A0A0A", "FFFFFF"
LIGHT_CODE_BG, DARK_CODE_BG, KDP_CODE_BG = "F2ECDD", "1A1A1A", "F2F2F2"
TEXT_TARGET, RULE_TARGET = 7.0, 3.0

# role: (light, dark, kdp)
ROLES = {
    "body text":                    ("1C1C1C", "ECE6D6", "000000"),
    "muted text":                   ("55503F", "C4BBA5", "333333"),
    "title and chapter headings":   ("5C4300", "E6C972", "000000"),
    "section headings":             ("6B5010", "C9A84C", "000000"),
    "links (underlined)":           ("6E5000", "FFD700", "6E5000"),
    "inline code":                  ("5E4508", "F0DEA8", "000000"),
    "code blocks":                  ("242424", "E8E2D2", "000000"),
}
FILLS = {
    "page":          (LIGHT_PAGE, DARK_PAGE, None),       # None: no page colour in print
    "code shading":  (LIGHT_CODE_BG, DARK_CODE_BG, KDP_CODE_BG),
}
RULES = {
    "table lines":   ("9C7F35", "C9A84C", "000000"),
}

EDITIONS = {"dark": 1, "kdp": 2}


def colour_map(table, edition):
    i = EDITIONS[edition]
    return {row[0]: row[i] for row in table.values()}


def luminance(hex_colour):
    channels = [int(hex_colour[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a, b):
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)
