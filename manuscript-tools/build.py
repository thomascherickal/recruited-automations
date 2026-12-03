"""Build editions from the light-mode file, once or on every save."""
import os
import pathlib
import re
import shutil
import tempfile
import time
import zipfile

from editions import Edition, Report
from page import add_print_panel, page_size_pt, remove_print_panel, set_page_colour
from recolour import convert_xml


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
    shutil.copymode(light_path, tmp_path)  # same permissions as your file, not the temp file's 0600
    os.replace(tmp_path, out_path)  # overwrites in one step on Windows, macOS, Linux and ChromeOS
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
