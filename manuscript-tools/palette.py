"""The RECRUITED colour system. Every text colour is checked against WCAG 2.x contrast.

Light mode is the edition you edit. Dark mode is generated from it by sync_dark.py.
Targets: 7:1 (WCAG AAA) for every text colour, on screen and on white paper;
3:1 (WCAG non-text) for table rules.
"""

# light hex -> dark hex, one entry per role, so each role maps unambiguously
TEXT_MAP = {
    "1C1C1C": "ECE6D6",  # body text
    "55503F": "C4BBA5",  # muted: bylines, captions, running heads, page numbers
    "5C4300": "E6C972",  # title, chapter headings, contents heading
    "6B5010": "C9A84C",  # section and subsection headings, series line
    "6E5000": "FFD700",  # links (always underlined)
    "5E4508": "F0DEA8",  # inline code
    "242424": "E8E2D2",  # code blocks
}
FILL_MAP = {
    "FBF8F1": "0A0A0A",  # page
    "F2ECDD": "1A1A1A",  # code block shading
}
BORDER_MAP = {
    "9C7F35": "C9A84C",  # table rules
}
LIGHT_PAGE, DARK_PAGE = "FBF8F1", "0A0A0A"
LIGHT_CODE_BG, DARK_CODE_BG = "F2ECDD", "1A1A1A"
TEXT_TARGET, RULE_TARGET = 7.0, 3.0


def luminance(hex_colour):
    channels = [int(hex_colour[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    lin = [c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4 for c in channels]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a, b):
    hi, lo = sorted((luminance(a), luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)
