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

The work is split across build.py, check.py, editions.py, page.py, recolour.py and palette.py,
all in this folder. Only Python's standard library is used.
"""
import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from build import default_name, sync, watch  # noqa: E402
from check import check  # noqa: E402
import palette  # noqa: E402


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
    print(f"Dark page colour: {palette.DARK_PAGE} (palette: {pathlib.Path(palette.__file__).resolve()})")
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
