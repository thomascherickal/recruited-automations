#!/usr/bin/env python3
"""Keep the dark-mode RECRUITED manuscript in sync with the light-mode one.

Edit only the light-mode .docx in Word. Then run:

    python sync_dark.py RECRUITED-light-mode-manuscript.docx -o RECRUITED-dark-mode-manuscript.docx
    python sync_dark.py LIGHT.docx -o DARK.docx --watch      # re-sync every time you save
    python sync_dark.py LIGHT.docx --check                    # contrast report only

What it does, part by part, without touching your text or layout:
- maps every colour in the light palette to its dark partner (palette.py);
- repairs any other colour you add while editing, so it still reads at 7:1 on black;
- drops Word theme-colour links on recoloured items, so the new colour sticks;
- darkens Word highlights, which are made for white pages;
- sets the dark page colour for screens, and puts a full-page dark panel behind
  the text in every page header, because Word does not print page colour by
  default. That keeps the dark edition readable on paper, in PDF exports and
  in other viewers.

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
from palette import (BORDER_MAP, DARK_CODE_BG, DARK_PAGE, FILL_MAP, LIGHT_CODE_BG, LIGHT_PAGE,
                     RULE_TARGET, TEXT_MAP, TEXT_TARGET, contrast)

HEX = r"[0-9A-Fa-f]{6}"
THEME_ATTRS = re.compile(r'\s+w:theme(?:Color|Tint|Shade|Fill|FillTint|FillShade)="[^"]*"')
HIGHLIGHT_MAP = {"yellow": "darkYellow", "green": "darkGreen", "cyan": "darkCyan", "magenta": "darkMagenta",
                 "blue": "darkBlue", "red": "darkRed", "lightGray": "darkGray", "white": "black"}
PANEL_ID = "recruited-dark-page"
VML_NS = ('xmlns:v="urn:schemas-microsoft-com:vml"', 'xmlns:o="urn:schemas-microsoft-com:office:office"')


def adjust_for_dark(hex_colour, background=DARK_PAGE, target=TEXT_TARGET):
    """Lighten a colour, keeping its hue, until it reaches `target` contrast on `background`."""
    hex_colour = hex_colour.upper()
    if contrast(hex_colour, background) >= target:
        return hex_colour
    r, g, b = (int(hex_colour[i:i + 2], 16) / 255 for i in (0, 2, 4))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    while l < 1:
        l = min(1.0, l + 0.02)
        cand = "".join(f"{round(c * 255):02X}" for c in colorsys.hls_to_rgb(h, l, s))
        if contrast(cand, background) >= target:
            return cand
    return "FFFFFF"


def darken_fill(hex_colour, text="ECE6D6", target=TEXT_TARGET):
    """Darken a shading colour until light body text on it reaches `target` contrast."""
    hex_colour = hex_colour.upper()
    if contrast(text, hex_colour) >= target:
        return hex_colour
    r, g, b = (int(hex_colour[i:i + 2], 16) / 255 for i in (0, 2, 4))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    while l > 0:
        l = max(0.0, l - 0.02)
        cand = "".join(f"{round(c * 255):02X}" for c in colorsys.hls_to_rgb(h, l, s))
        if contrast(text, cand) >= target:
            return cand
    return "000000"  # pragma: no cover - lightness 0 always passes for light text


class Report:
    def __init__(self):
        self.mapped = 0
        self.repaired = {}

    def note(self, old, new, kind):
        if old.upper() in TEXT_MAP or old.upper() in FILL_MAP or old.upper() in BORDER_MAP:
            self.mapped += 1
        elif old.upper() != new.upper() or kind == "auto":
            self.repaired[f"{kind} {old}"] = new


def _strip_theme(tag):
    return THEME_ATTRS.sub("", tag)


def convert_xml(xml, report):
    """Recolour one WordprocessingML part. Returns the new XML text."""

    def run_colour(m):
        tag, old = m.group(0), m.group(1)
        if old.lower() == "auto":
            new = TEXT_MAP["1C1C1C"]
            report.note("auto", new, "auto")
        else:
            new = TEXT_MAP.get(old.upper()) or adjust_for_dark(old)
            report.note(old, new, "text")
        return _strip_theme(tag.replace(f'w:val="{old}"', f'w:val="{new}"'))

    def fill(m):
        tag, old = m.group(0), m.group(1)
        if old.lower() == "auto":
            return tag
        new = FILL_MAP.get(old.upper()) or darken_fill(old)
        report.note(old, new, "fill")
        return _strip_theme(tag.replace(f'w:fill="{old}"', f'w:fill="{new}"'))

    def border(m):
        tag, old = m.group(0), m.group(1)
        if old.lower() == "auto":
            return tag
        new = BORDER_MAP.get(old.upper()) or adjust_for_dark(old, target=RULE_TARGET)
        report.note(old, new, "border")
        return _strip_theme(tag.replace(f'w:color="{old}"', f'w:color="{new}"'))

    xml = re.sub(rf'<w:color\b[^>]*?w:val="({HEX}|auto)"[^>]*/>', run_colour, xml)
    xml = re.sub(rf'<w:shd\b[^>]*?w:fill="({HEX}|auto)"[^>]*/>', fill, xml)
    xml = re.sub(rf'<w:(?:top|bottom|left|right|start|end|insideH|insideV|between|bar)\b[^>]*?w:color="({HEX}|auto)"[^>]*/>',
                 border, xml)
    xml = re.sub(r'<w:highlight w:val="(\w+)"/>',
                 lambda m: f'<w:highlight w:val="{HIGHLIGHT_MAP.get(m.group(1), m.group(1))}"/>', xml)
    xml = re.sub(rf'(<w:background\b[^>]*w:color=")({HEX})(")', rf"\g<1>{DARK_PAGE}\g<3>", xml)
    return xml


def ensure_page_colour(document_xml):
    if "<w:background " in document_xml:
        return document_xml
    return re.sub(r"(<w:document\b[^>]*>)", rf'\1<w:background w:color="{DARK_PAGE}"/>', document_xml, count=1)


def page_size_pt(document_xml):
    m = re.search(r'<w:pgSz\b[^>]*w:w="(\d+)"[^>]*w:h="(\d+)"', document_xml)
    return (int(m.group(1)) / 20, int(m.group(2)) / 20) if m else (612.0, 792.0)


def add_print_panel(header_xml, width, height):
    """Put a full-page dark rectangle behind the text, anchored in the header, so it prints."""
    if PANEL_ID in header_xml:
        return header_xml
    root = re.match(r"(<\?xml[^>]*\?>\s*)?(<w:hdr\b[^>]*>)", header_xml)
    tag = root.group(2)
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


def sync(light_path, dark_path):
    """Write the dark edition. Returns a Report."""
    report = Report()
    light_path, dark_path = pathlib.Path(light_path), pathlib.Path(dark_path)
    with zipfile.ZipFile(light_path) as src:
        document_xml = src.read("word/document.xml").decode("utf8")
        width, height = page_size_pt(document_xml)
        with tempfile.NamedTemporaryFile(delete=False, suffix=".docx", dir=dark_path.parent or ".") as tmp:
            tmp_path = pathlib.Path(tmp.name)
        with zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as out:
            for info in src.infolist():
                data = src.read(info.filename)
                name = info.filename
                if name.startswith("word/") and name.endswith(".xml"):
                    xml = convert_xml(data.decode("utf8"), report)
                    if name == "word/document.xml":
                        xml = ensure_page_colour(xml)
                    if re.fullmatch(r"word/header\d*\.xml", name):
                        xml = add_print_panel(xml, width, height)
                    data = xml.encode("utf8")
                out.writestr(info, data)
    shutil.move(str(tmp_path), dark_path)
    return report


def check(light_path):
    """Contrast report for the palette and for any extra colours in the light file."""
    rows, ok = [], True
    for light, dark in TEXT_MAP.items():
        values = (contrast(light, LIGHT_PAGE), contrast(light, "FFFFFF"), contrast(dark, DARK_PAGE))
        passed = min(values) >= TEXT_TARGET
        ok &= passed
        rows.append(f"[{'ok' if passed else '!!'}] text {light} -> {dark}: light page {values[0]:.1f}, "
                    f"white paper {values[1]:.1f}, dark page {values[2]:.1f}")
    for light, dark in BORDER_MAP.items():
        values = (contrast(light, LIGHT_PAGE), contrast(dark, DARK_PAGE))
        passed = min(values) >= RULE_TARGET
        ok &= passed
        rows.append(f"[{'ok' if passed else '!!'}] rule {light} -> {dark}: {values[0]:.1f}, {values[1]:.1f}")
    code = (contrast("242424", LIGHT_CODE_BG), contrast("E8E2D2", DARK_CODE_BG))
    rows.append(f"[{'ok' if min(code) >= TEXT_TARGET else '!!'}] code on shading: light {code[0]:.1f}, dark {code[1]:.1f}")
    ok &= min(code) >= TEXT_TARGET
    with zipfile.ZipFile(light_path) as src:
        xml = "".join(src.read(n).decode("utf8") for n in src.namelist() if n.startswith("word/") and n.endswith(".xml"))
    extra = sorted({c.upper() for c in re.findall(rf'<w:color\b[^>]*?w:val="({HEX})"', xml)} - set(TEXT_MAP))
    for c in extra:
        light_ok = contrast(c, LIGHT_PAGE) >= TEXT_TARGET
        ok &= light_ok
        rows.append(f"[{'ok' if light_ok else '!!'}] extra colour {c} in your edits: light page "
                    f"{contrast(c, LIGHT_PAGE):.1f}; dark edition will use {adjust_for_dark(c)}")
    return rows, ok


def watch(light_path, dark_path, interval=2.0, cycles=None, log=print):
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
                report = sync(light_path, dark_path)
                log(f"synced {light_path.name} -> {pathlib.Path(dark_path).name}: "
                    f"{report.mapped} palette colours, {len(report.repaired)} repaired")
                last = stamp
            except (zipfile.BadZipFile, KeyError, OSError) as exc:  # Word may still be writing
                log(f"waiting for Word to finish saving ({exc.__class__.__name__})")
        if cycles is None or seen < cycles:
            time.sleep(interval)
    return last


def main(argv=None):
    ap = argparse.ArgumentParser(description="Generate the dark-mode manuscript from the light-mode one.")
    ap.add_argument("light", help="The light-mode .docx you edit")
    ap.add_argument("-o", "--out", help="Dark-mode .docx to write (default: replaces 'light' with 'dark' in the name)")
    ap.add_argument("--check", action="store_true", help="Only print the contrast report")
    ap.add_argument("--watch", action="store_true", help="Keep running and re-sync on every save")
    ap.add_argument("--interval", type=float, default=2.0)
    a = ap.parse_args(argv)
    light = pathlib.Path(a.light)
    out = pathlib.Path(a.out) if a.out else light.with_name(light.name.replace("light", "dark"))
    if out.resolve() == light.resolve():
        ap.error("the output would overwrite the light-mode file; pass -o")
    rows, ok = check(light)
    print("\n".join(rows))
    if a.check:
        return 0 if ok else 1
    if a.watch:
        print(f"Watching {light} (Ctrl+C to stop)")
        try:
            watch(light, out, a.interval)
        except KeyboardInterrupt:
            print("stopped")
        return 0
    report = sync(light, out)
    print(f"Wrote {out}: {report.mapped} palette colours mapped, {len(report.repaired)} other colours repaired")
    for k, v in report.repaired.items():
        print(f"  {k} -> {v}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
