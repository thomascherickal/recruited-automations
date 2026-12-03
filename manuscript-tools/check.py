"""The contrast report for all three editions, plus any colours you added to the light file."""
import re
import zipfile

from editions import Edition
from palette import (DARK_CODE_BG, DARK_PAGE, KDP_CODE_BG, LIGHT_CODE_BG, LIGHT_PAGE, PAPER, ROLES, RULE_TARGET,
                     RULES, TEXT_TARGET, contrast)
from recolour import HEX

LIGHT_TEXT_COLOURS = {row[0] for row in ROLES.values()}


def check(light_path):
    """Contrast report for every role in every edition, plus colours you added in the light file."""
    rows, ok = [], True

    def line(passed, text):
        nonlocal ok
        ok &= passed
        rows.append(f"[{'ok' if passed else '!!'}] {text}")

    for role, (light, dark, kdp) in ROLES.items():
        v = (contrast(light, LIGHT_PAGE), contrast(light, PAPER), contrast(dark, DARK_PAGE), contrast(kdp, PAPER))
        line(min(v) >= TEXT_TARGET, f"{role}: light {light} {v[0]:.1f} (paper {v[1]:.1f}), "
                                    f"dark {dark} {v[2]:.1f}, KDP {kdp} {v[3]:.1f}")
    for role, (light, dark, kdp) in RULES.items():
        v = (contrast(light, LIGHT_PAGE), contrast(dark, DARK_PAGE), contrast(kdp, PAPER))
        line(min(v) >= RULE_TARGET, f"{role}: light {v[0]:.1f}, dark {v[1]:.1f}, KDP {v[2]:.1f}")
    code = (contrast(ROLES["code blocks"][0], LIGHT_CODE_BG), contrast(ROLES["code blocks"][1], DARK_CODE_BG),
            contrast(ROLES["code blocks"][2], KDP_CODE_BG))
    line(min(code) >= TEXT_TARGET, f"code on shading: light {code[0]:.1f}, dark {code[1]:.1f}, KDP {code[2]:.1f}")
    with zipfile.ZipFile(light_path) as src:
        xml = "".join(src.read(n).decode("utf8") for n in src.namelist() if n.startswith("word/") and n.endswith(".xml"))
    dark_ed, kdp_ed = Edition("dark"), Edition("kdp")
    for c in sorted({c.upper() for c in re.findall(rf'<w:color\b[^>]*?w:val="({HEX})"', xml)} - LIGHT_TEXT_COLOURS):
        line(contrast(c, LIGHT_PAGE) >= TEXT_TARGET,
             f"extra colour {c} in your edits: light page {contrast(c, LIGHT_PAGE):.1f}; "
             f"dark will use {dark_ed.fix_text(c)}, KDP will use {kdp_ed.fix_text(c)}")
    return rows, ok
