"""Recolour one WordprocessingML part (document, styles, headers, footers) for one edition."""
import re

from palette import RULE_TARGET

HEX = r"[0-9A-Fa-f]{6}"
THEME_ATTRS = re.compile(r'\s+w:theme(?:Color|Tint|Shade|Fill|FillTint|FillShade)="[^"]*"')
BORDERS = r"top|bottom|left|right|start|end|insideH|insideV|between|bar"


def _strip_theme(tag):
    return THEME_ATTRS.sub("", tag)


def convert_xml(xml, ed, report):
    """Recolour one WordprocessingML part for edition `ed`."""

    def run_colour(m):
        tag, old = m.group(0), m.group(1)
        if old.lower() == "auto":
            if not ed.auto_text:
                return tag
            report.note("auto", ed.auto_text, "text", False)
            return tag.replace('w:val="auto"', f'w:val="{ed.auto_text}"')
        known = old.upper() in ed.text
        new = ed.text[old.upper()] if known else ed.fix_text(old)
        report.note(old, new, "text", known)
        return _strip_theme(tag.replace(f'w:val="{old}"', f'w:val="{new}"'))

    def fill(m):
        tag, old = m.group(0), m.group(1)
        if old.lower() == "auto":
            return tag
        known = old.upper() in ed.fills
        new = ed.fills[old.upper()] if known else ed.fix_fill(old)
        report.note(old, new, "fill", known)
        return _strip_theme(tag.replace(f'w:fill="{old}"', f'w:fill="{new}"'))

    def border(m):
        tag, old = m.group(0), m.group(1)
        if old.lower() == "auto":
            return tag
        known = old.upper() in ed.rules
        new = ed.rules[old.upper()] if known else ed.fix_text(old, RULE_TARGET)
        report.note(old, new, "border", known)
        return _strip_theme(tag.replace(f'w:color="{old}"', f'w:color="{new}"'))

    xml = re.sub(rf'<w:color\b[^>]*?w:val="({HEX}|auto)"[^>]*/>', run_colour, xml)
    xml = re.sub(rf'<w:shd\b[^>]*?w:fill="({HEX}|auto)"[^>]*/>', fill, xml)
    xml = re.sub(rf'<w:(?:{BORDERS})\b[^>]*?w:color="({HEX}|auto)"[^>]*/>', border, xml)
    if ed.highlights:
        xml = re.sub(r'<w:highlight w:val="(\w+)"/>',
                     lambda m: f'<w:highlight w:val="{ed.highlights.get(m.group(1), m.group(1))}"/>', xml)
    return xml
