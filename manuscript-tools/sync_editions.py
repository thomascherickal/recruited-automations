#!/usr/bin/env python3
"""Keep the dark-mode and KDP print editions of RECRUITED in sync with the light-mode one.

Edit only the light-mode .docx in Word. Then run:

    python sync_editions.py RECRUITED-light-mode-manuscript.docx            # writes both editions
    python sync_editions.py RECRUITED-light-mode-manuscript.docx --watch    # re-syncs on every save
    python sync_editions.py RECRUITED-light-mode-manuscript.docx --check    # contrast report only
    python sync_editions.py LIGHT.docx --only kdp --kdp out/KDP.docx       # one edition, custom name

Only colours change. Your text, headings, table of contents, page size, margins and
headers are copied exactly. Per edition:

DARK  maps the palette to its dark partners, lightens any other colour you add until
      it reads at 7:1 on black, darkens shading and Word highlights, sets the dark page
      colour, and puts a full-page dark panel behind every page so it also prints dark.
KDP   maps the palette to black ink on white paper, darkens any other colour you add
      until it reads at 7:1 on white, lightens shading, removes the page colour, and
      keeps links in an underlined dark gold that prints as a dark grey.

Only Python's standard library is used.
"""
import argparse
import colorsys
import pathlib
import re
import shutil
import sys
import tempfile
import time
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from palette import (DARK_CODE_BG, DARK_PAGE, FILLS, KDP_CODE_BG, LIGHT_CODE_BG, LIGHT_PAGE, PAPER, ROLES,
                     RULE_TARGET, RULES, TEXT_TARGET, colour_map, contrast)

HEX = r"[0-9A-Fa-f]{6}"
THEME_ATTRS = re.compile(r'\s+w:theme(?:Color|Tint|Shade|Fill|FillTint|FillShade)="[^"]*"')
DARK_HIGHLIGHTS = {"yellow": "darkYellow", "green": "darkGreen", "cyan": "darkCyan", "magenta": "darkMagenta",
                   "blue": "darkBlue", "red": "darkRed", "lightGray": "darkGray", "white": "black"}
PANEL_ID = "recruited-dark-page"
VML_NS = ('xmlns:v="urn:schemas-microsoft-com:vml"', 'xmlns:o="urn:schemas-microsoft-com:office:office"')
LIGHT_TEXT_COLOURS = {row[0] for row in ROLES.values()}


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
    xml = re.sub(rf'<w:(?:top|bottom|left|right|start|end|insideH|insideV|between|bar)\b[^>]*?w:color="({HEX}|auto)"[^>]*/>',
                 border, xml)
    if ed.highlights:
        xml = re.sub(r'<w:highlight w:val="(\w+)"/>',
                     lambda m: f'<w:highlight w:val="{ed.highlights.get(m.group(1), m.group(1))}"/>', xml)
    return xml


def set_page_colour(document_xml, page):
    """Set, add or (page=None) remove the document's page colour."""
    if page is None:
        return re.sub(r"<w:background\b[^>]*/>", "", document_xml)
    if "<w:background " in document_xml:
        return re.sub(rf'(<w:background\b[^>]*w:color=")({HEX})(")', rf"\g<1>{page}\g<3>", document_xml)
    return re.sub(r"(<w:document\b[^>]*>)", rf'\1<w:background w:color="{page}"/>', document_xml, count=1)


def page_size_pt(document_xml):
    m = re.search(r'<w:pgSz\b[^>]*w:w="(\d+)"[^>]*w:h="(\d+)"', document_xml)
    return (int(m.group(1)) / 20, int(m.group(2)) / 20) if m else (612.0, 792.0)


def add_print_panel(header_xml, width, height):
    """Put a full-page dark rectangle behind the text, anchored in the header, so dark pages print dark."""
    if PANEL_ID in header_xml:
        return header_xml
    tag = re.search(r"<w:hdr\b[^>]*>", header_xml).group(0)
    new_tag = tag
    for ns in VML_NS:
        if ns.split("=")[0] not in tag:
            new_tag = new_tag[:-1] + " " + ns + ">"
    bleed = 9
    panel = (f'<w:r><w:pict><v:rect id="{PANEL_ID}" o:allowincell="f" stroked="f" fillcolor="#{DARK_PAGE}" '
             f'style="position:absolute;margin-left:{-bleed}pt;margin-top:{-bleed}pt;'
             f'width:{width + 2 * bleed}pt;height:{height + 2 * bleed}pt;z-index:-251660288;'
             f'mso-position-horizontal-relative:page;mso-position-vertical-relative:page"/></w:pict></w:r>')
    xml = header_xml.replace(tag, new_tag, 1)
    first = re.search(r"<w:p\b[^>]*?/>|<w:p\b[^>]*>", xml)
    if first is None:
        return xml.replace("</w:hdr>", f"<w:p>{panel}</w:p></w:hdr>")
    if first.group(0).endswith("/>"):
        opening = first.group(0)[:-2].rstrip() + ">"
        return xml[:first.start()] + opening + panel + "</w:p>" + xml[first.end():]
    at = first.end()
    ppr = re.match(r"\s*<w:pPr>.*?</w:pPr>", xml[at:], flags=re.S)
    if ppr:
        at += ppr.end()
    return xml[:at] + panel + xml[at:]


def remove_print_panel(header_xml):
    return re.sub(rf'<w:r><w:pict><v:rect id="{PANEL_ID}"[^>]*/></w:pict></w:r>', "", header_xml)


def build(light_path, out_path, edition):
    """Write one edition derived from the light-mode file. Returns a Report."""
    ed, report = Edition(edition), Report(edition)
    out_path = pathlib.Path(out_path)
    with zipfile.ZipFile(light_path) as src:
        width, height = page_size_pt(src.read("word/document.xml").decode("utf8"))
        with tempfile.NamedTemporaryFile(delete=False, suffix=".docx", dir=out_path.parent) as tmp:
            tmp_path = pathlib.Path(tmp.name)
        with zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as out:
            for info in src.infolist():
                data, name = src.read(info.filename), info.filename
                if name.startswith("word/") and name.endswith(".xml"):
                    xml = convert_xml(data.decode("utf8"), ed, report)
                    if name == "word/document.xml":
                        xml = set_page_colour(xml, ed.page)
                    elif name == "word/settings.xml" and ed.page is None:
                        xml = xml.replace("<w:displayBackgroundShape/>", "")
                    elif re.fullmatch(r"word/header\d*\.xml", name):
                        xml = add_print_panel(xml, width, height) if ed.page else remove_print_panel(xml)
                    data = xml.encode("utf8")
                out.writestr(info, data)
    shutil.move(str(tmp_path), out_path)
    return report


def default_name(light_path, edition):
    light_path = pathlib.Path(light_path)
    swaps = {"dark": ("light-mode", "dark-mode"), "kdp": ("light-mode", "KDP-6x9")}
    old, new = swaps[edition]
    if old in light_path.name:
        return light_path.with_name(light_path.name.replace(old, new))
    return light_path.with_name(f"{light_path.stem}-{edition}{light_path.suffix}")


def sync(light_path, outputs):
    """Build every edition in `outputs` ({edition: path}). Returns {edition: Report}."""
    return {edition: build(light_path, path, edition) for edition, path in outputs.items()}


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


def watch(light_path, outputs, interval=2.0, cycles=None, log=print):
    """Re-sync whenever the light file changes. `cycles` limits the loop (for tests)."""
    light_path = pathlib.Path(light_path)
    last, seen = None, 0
    while cycles is None or seen < cycles:
        seen += 1
        try:
            stamp = light_path.stat().st_mtime_ns
        except FileNotFoundError:
            stamp = None
        if stamp is not None and stamp != last:
            try:
                reports = sync(light_path, outputs)
                log("synced " + ", ".join(f"{e} ({len(r.repaired)} repaired)" for e, r in reports.items()))
                last = stamp
            except (zipfile.BadZipFile, KeyError, OSError) as exc:  # Word may still be writing
                log(f"waiting for Word to finish saving ({exc.__class__.__name__})")
        if cycles is None or seen < cycles:
            time.sleep(interval)
    return last


def main(argv=None):
    ap = argparse.ArgumentParser(description="Build the dark-mode and KDP editions from the light-mode manuscript.")
    ap.add_argument("light", help="The light-mode .docx you edit")
    ap.add_argument("--dark", help="Dark-mode output (default: 'light-mode' becomes 'dark-mode' in the name)")
    ap.add_argument("--kdp", help="KDP output (default: 'light-mode' becomes 'KDP-6x9' in the name)")
    ap.add_argument("--only", choices=("dark", "kdp"), help="Build just one edition")
    ap.add_argument("--check", action="store_true", help="Only print the contrast report")
    ap.add_argument("--watch", action="store_true", help="Keep running and re-sync on every save")
    ap.add_argument("--interval", type=float, default=2.0)
    a = ap.parse_args(argv)
    light = pathlib.Path(a.light)
    wanted = [a.only] if a.only else ["dark", "kdp"]
    outputs = {e: pathlib.Path(getattr(a, e) or default_name(light, e)) for e in wanted}
    if any(p.resolve() == light.resolve() for p in outputs.values()):
        ap.error("an output would overwrite the light-mode file")
    rows, ok = check(light)
    print("\n".join(rows))
    if a.check:
        return 0 if ok else 1
    if a.watch:
        print(f"Watching {light} (Ctrl+C to stop)")
        try:
            watch(light, outputs, a.interval)
        except KeyboardInterrupt:
            print("stopped")
        return 0
    for edition, report in sync(light, outputs).items():
        print(f"Wrote {outputs[edition]}: {report.mapped} palette colours mapped, "
              f"{len(report.repaired)} other colours repaired")
        for k, v in report.repaired.items():
            print(f"  {k} -> {v}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
