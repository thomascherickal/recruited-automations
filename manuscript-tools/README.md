# RECRUITED Manuscript Tools

Edit **only** `RECRUITED-light-mode-manuscript.docx`. `sync_editions.py` rebuilds the other two editions from it
in one run:

- `RECRUITED-dark-mode-manuscript.docx`, for reading on screens
- `RECRUITED-KDP-6x9-manuscript.docx`, the black-on-white file you upload to Kindle Direct Publishing

It changes colours only. Your text, headings, table of contents, 6x9 page size, mirror margins, section breaks,
running heads and page numbers are copied exactly.

## Use

Put the three manuscripts in one folder with the tool's seven Python files (`sync_editions.py`, `build.py`,
`check.py`, `editions.py`, `page.py`, `recolour.py` and `palette.py`), then run:

```bash
python sync_editions.py RECRUITED-light-mode-manuscript.docx            # rebuilds dark and KDP
python sync_editions.py RECRUITED-light-mode-manuscript.docx --watch    # rebuilds both on every save
python sync_editions.py RECRUITED-light-mode-manuscript.docx --check    # contrast report only
```

| Option | What it does |
|---|---|
| (none) | Writes both editions. Output names replace "light-mode" with "dark-mode" and "KDP-6x9". |
| `--dark PATH` | Writes the dark edition to `PATH` instead. |
| `--kdp PATH` | Writes the KDP edition to `PATH` instead. |
| `--only dark` or `--only kdp` | Rebuilds just that edition. |
| `--watch` | Keeps running and rebuilds every time you save in Word (checks every 2 seconds; Ctrl+C stops it). |
| `--interval N` | Seconds between checks in `--watch` mode. |
| `--check` | Prints the contrast report only. Exit code 1 means a colour is below target. |

Every run first prints the dark page colour and the full path of the `palette.py` it loaded, for example
`Dark page colour: 000000 (palette: /home/you/recruited-automations/manuscript-tools/palette.py)`. If it shows
another colour or another folder, Python is using an older copy: replace that file or run `git pull`, then run the
tool again. After that it prints the contrast report. The tool refuses to run if an output path would overwrite the
light-mode file. Each edition is written to a temporary file and then moved into place, so a half-written file
never replaces a good one. If Word is still saving when `--watch` looks, it waits and tries again.

Needs Python 3.10 or newer and nothing else. The tests need `pytest` and `pytest-cov`.

## Before You Upload to KDP

1. Save the light-mode file in Word.
2. Run `python sync_editions.py RECRUITED-light-mode-manuscript.docx --only kdp`.
3. Open `RECRUITED-KDP-6x9-manuscript.docx` in Word, right-click the table of contents and choose
   **Update Field > Update entire table** if you changed headings or page flow.
4. Upload that file to KDP.

## The Colour System

Every text colour reaches at least 7:1 contrast (WCAG AAA) on its page, on screen and on white paper.
Table lines reach at least 3:1. The colours live in `palette.py`; `--check` recomputes every figure.

| Role | Light mode (you edit) | Dark mode | KDP print |
|---|---|---|---|
| Page | FBF8F1 ivory | 000000 black | white paper (no page colour) |
| Body text | 1C1C1C | ECE6D6 | 000000 |
| Muted (bylines, running heads, page numbers) | 55503F | C4BBA5 | 333333 |
| Title and chapter headings | 5C4300 | E6C972 | 000000 |
| Section headings | 6B5010 | C9A84C | 000000 |
| Links (underlined) | 6E5000 | FFD700 | 6E5000 |
| Inline code | 5E4508 | F0DEA8 | 000000 |
| Code blocks | 242424 on F2ECDD | E8E2D2 on 1A1A1A | 000000 on F2F2F2 |
| Table lines | 9C7F35 | C9A84C | 000000 |

KDP links stay dark gold and underlined, so they still read as links in the ebook preview and print as a dark
grey that passes 7.5:1 on white.

## What Happens to Your Own Edits

| You do this in the light file | Dark edition | KDP edition |
|---|---|---|
| Colour some text yourself | Same hue, lightened until it reads at 7:1 on black | Same hue, darkened until it reads at 7:1 on white |
| Shade a cell or paragraph | Darkened until light text on it reads at 7:1 | Lightened until black text on it reads at 7:1 |
| Add a border in a new colour | Lightened to 3:1 on black | Darkened to 3:1 on white |
| Use a Word highlight | Switched to its dark version (yellow becomes dark yellow) | Kept as it is |
| Leave text on "Automatic" | Set to the dark body colour | Kept automatic (black) |

Word theme-colour links are removed from anything the tool recolours, so the new colour sticks. `--check` lists
every colour you added that is not in the palette, shows its contrast on the light page, and shows the colour
each edition will use instead.

## Printing

- **Light mode** prints as dark text on white paper, because Word skips the ivory page colour by default.
  Every colour above still passes 7:1 on white.
- **Dark mode** prints dark. Word does not print page colour by default, so the tool also puts a full-page
  dark panel behind the text in every page header. Headers print, so the pages stay dark on paper, in PDF
  exports and in other viewers. It uses a lot of ink; for paper, use the KDP or light edition.
- **KDP print** has no page colour and no dark panel. If either ever turns up in the source, the tool removes it,
  so the KDP file is always black ink on white paper.

## Tests

```bash
python -m pytest -q -p no:cacheprovider -o addopts="" --cov=. --cov-config=.coveragerc --cov-fail-under=100
```

28 tests cover every line and branch of all seven modules: colour mapping for both editions, contrast repair, page
colour, the print panel, the KDP clean-up, `--check`, `--watch`, every command-line option, running as a script, and
how files are written (an existing output is replaced in one step and keeps your file's permissions).

The tool works the same on Windows, macOS, Linux and ChromeOS. On Windows, run it with `py` instead of `python`.

| Module | Job |
|---|---|
| `sync_editions.py` | The command line |
| `build.py` | Builds editions, once or on every save |
| `check.py` | The contrast report |
| `editions.py` | What differs between dark and KDP, and the colour repair maths |
| `recolour.py` | Recolours text, shading and borders in the Word XML |
| `page.py` | Page colour and the dark print panel |
| `palette.py` | Every colour, in one table |

Every file in this folder, tests included, is below 100 lines (see `AGENTS.md` at the top of the repository).
