# recruited-automations

Companion code for **The Inbound Recruiter Blueprint: How to Make Recruiters Chase You (RECRUITED)** by Thomas Cherickal, Generative AI Consultant, The Digital Futurist.

Book: thomascherickal.com and thedigitalfuturist.com

## Quick Start

    git clone https://github.com/thomascherickal/recruited-automations
    cd recruited-automations
    pip install -r requirements.txt
    cp .env.example .env      # add one key; OpenRouter's free router costs nothing
    pytest                    # offline, mock provider, fails below 100% coverage
    # put your own files in data/ (git-ignored), for example data/resume.txt
    python 01_positioning/extract_positioning.py data/resume.txt

## One Switch

Every script calls `llm.call()`. Pick the engine with `--provider` or `RECRUITED_PROVIDER`: `claude`, `gemini`, `openrouter` (default, free router), `ollama` (local), or `mock` (tests). The one exception is `03_gemini/gemini_fit.py`, which defaults to `gemini` because it is the Chapter 3 Gemini example.

## The Flywheel Run

One command turns the whole Inbound Flywheel once and writes a digest for you to review. It drafts and reminds. It never sends, posts or applies.

    python recruited.py doctor
    python recruited.py weekly --config examples/flywheel.example.json --base examples --provider mock --today 2027-01-07

Copy `examples/flywheel.example.json` into `data/` and point it at your own files when you are ready.

## Automation Features by Chapter

| Chapter | Script | What it does |
|---|---|---|
| 1 | `01_positioning/market_scan.py` | Counts repeating skills across job descriptions, buckets them, lists your gaps |
| 2 | `02_claude/guarded_agent.py` (tools in `agent_tools.py`) | A tool-using agent with a sandbox, an allowlist, a step cap and an audit log, on any provider |
| 3 | `03_gemini/radar_pipeline.py` (rule stages in `radar_stages.py`) | Scout, Analyst, Writer and Reviewer stages over a saved job feed; approved drafts wait in a queue |
| 4 | `04_signal/headline_lint.py` | Checks the 220-character limit, keywords in the first 60 characters, clichés and proof |
| 5 | `05_proof/fact_guard.py` | Flags any number in a draft that your own notes do not contain |
| 6 | `06_seo/identity_check.py`, `06_seo/llms_txt.py` | Finds name, title and location mismatches; writes llms.txt |
| 7 | `07_outreach/followups.py`, `07_outreach/scam_check.py` | Day 3, 7 and 14 follow-ups with a calendar export; fake-job warning signs |
| 8 | `08_offer/band.py`, `08_offer/offer_score.py` | Salary band and anchor from several sources; offers scored on discounted money plus your ratings |
| All | `recruited.py` (stages in `flywheel.py`) | The weekly Flywheel Run and a setup doctor |

## Tests

`pytest` runs 279 offline tests and fails if line or branch coverage drops below 100%. No keys, no network: model providers, the `claude` CLI, the Agent SDK and Google ADK are replaced with stand-ins, and every model call uses the mock provider.

| Suite | Folder | Tests | What it proves |
|---|---|---|---|
| Unit | `tests/unit` | 54 | Each function and provider adapter in isolation |
| Smoke | `tests/smoke` | 118 | Every module imports, every command prints its help, and every script and test file stays below 100 lines |
| Functional | `tests/functional` | 62 | Every feature does what its chapter says |
| Integration | `tests/integration` | 14 | Modules working together, including the full Flywheel Run |
| Regression | `tests/regression` | 20 | Fixed bugs stay fixed, including Windows-only ones; golden outputs do not drift |
| End-to-end | `tests/e2e` | 11 | Real subprocess runs of the tools, exactly as you type them |

Run one suite with `pytest -m smoke` (or `unit`, `functional`, `integration`, `regression`, `e2e`). The `tests` workflow runs them in that order on every push.

### Windows, macOS, Linux and ChromeOS

The same commands work on every operating system. The `tests` workflow runs every suite on Windows, macOS and Ubuntu, each on Python 3.12 and the newest Python 3. ChromeOS runs Python in its Linux container (Settings > Developers > Linux development environment), so the Ubuntu jobs cover it. On Windows, use PowerShell or Command Prompt in the repository folder:

    py -m pip install -r requirements.txt
    py -m pytest

`02_claude/agent_sdk_example.py` and `03_gemini/adk_radar/agent.py` need their own SDKs (`pip install claude-agent-sdk google-adk`). The tests replace both SDKs with stand-ins, so you do not need them to run the tests.

## Rules for Contributors and Coding Agents

`AGENTS.md` holds the house rules: every script file and every test file below 100 lines, the cross-platform rules (`pathlib`, UTF-8, `shutil.which`, `os.replace`) and the 100% coverage gate. `tests/smoke/test_file_size.py` enforces the 100-line rule.

## Keeping the Dark-Mode and KDP Manuscripts in Sync

The manuscript comes in three Word editions: light mode, dark mode and KDP print. Edit only the light-mode file.
`manuscript-tools/sync_editions.py` rebuilds the dark-mode and KDP files from it in one run, changing colours
only, never your text, headings, table of contents or 6x9 layout. It needs Python 3.10 or newer and nothing else.

    cd manuscript-tools
    python sync_editions.py RECRUITED-light-mode-manuscript.docx
    python sync_editions.py RECRUITED-light-mode-manuscript.docx --watch
    python sync_editions.py RECRUITED-light-mode-manuscript.docx --check
    python sync_editions.py RECRUITED-light-mode-manuscript.docx --only kdp

- The first command rebuilds both editions once. Output names replace "light-mode" with "dark-mode" and with
  "KDP-6x9", so you get `RECRUITED-dark-mode-manuscript.docx` and `RECRUITED-KDP-6x9-manuscript.docx`.
- `--watch` keeps running and rebuilds both every time you save in Word. Press Ctrl+C to stop it.
- `--check` prints a contrast report for all three editions and exits with code 1 if any colour is below target.
- `--only dark` or `--only kdp` rebuilds one edition. `--dark PATH` and `--kdp PATH` choose the output files.
- The tool refuses to overwrite the light-mode file, and writes each edition to a temporary file before moving it
  into place.
- Keep `build.py`, `check.py`, `editions.py`, `page.py`, `recolour.py` and `palette.py` in the same folder as
  `sync_editions.py`.
- The first line of every run shows the dark page colour and the `palette.py` it loaded. It should read
  `Dark page colour: 000000`; anything else means an older `palette.py` is being used, so run `git pull` first.

### Before You Upload to KDP

1. Save the light-mode file in Word.
2. Run `python sync_editions.py RECRUITED-light-mode-manuscript.docx --only kdp`.
3. Open the KDP file in Word and update the table of contents (right-click it, **Update Field > Update entire
   table**) if you changed headings or page flow.
4. Upload `RECRUITED-KDP-6x9-manuscript.docx` to KDP.

### Colours and Contrast

Every text colour reaches at least 7:1 contrast (WCAG AAA) on its page, on screen and on white paper.
Table lines reach at least 3:1. `palette.py` holds the colours and `--check` recomputes every figure.

| Role | Light mode (you edit) | Dark mode | KDP print |
|---|---|---|---|
| Page | FBF8F1 | 000000 | white paper |
| Body text | 1C1C1C | ECE6D6 | 000000 |
| Muted text (bylines, running heads, page numbers) | 55503F | C4BBA5 | 333333 |
| Title and chapter headings | 5C4300 | E6C972 | 000000 |
| Section headings | 6B5010 | C9A84C | 000000 |
| Links (underlined) | 6E5000 | FFD700 | 6E5000 |
| Inline code | 5E4508 | F0DEA8 | 000000 |
| Code blocks | 242424 on F2ECDD | E8E2D2 on 1A1A1A | 000000 on F2F2F2 |
| Table lines | 9C7F35 | C9A84C | 000000 |

### Your Own Edits

- Text you colour yourself keeps its hue. The dark edition lightens it until it reads at 7:1 on black; the KDP
  edition darkens it until it reads at 7:1 on white.
- Cell and paragraph shading is darkened for dark mode and lightened for KDP, so the text on it reads at 7:1.
- Word theme-colour links are removed from recoloured items, so the new colour sticks.
- Word highlights switch to their dark versions in dark mode (yellow to dark yellow) and stay as they are in KDP.
- `--check` lists any colour you added that is not in the palette, with the colour each edition will use.

### Printing

- **Light mode** prints as dark text on white paper, because Word skips the ivory page colour by default.
  Every colour above still passes 7:1 on white.
- **Dark mode** prints dark. Word does not print page colour by default, so the tool also places a full-page
  dark panel behind the text in every page header, and headers do print. Pages stay dark on paper, in PDF
  exports and in other viewers. It uses a lot of ink, so use the KDP or light edition for paper.
- **KDP print** is black ink on white paper, with no page colour and no dark panel. The tool strips either if it
  ever appears in the source.

### Tests

    cd manuscript-tools
    python -m pytest -q -p no:cacheprovider -o addopts="" --cov=. --cov-config=.coveragerc --cov-fail-under=100

28 tests cover every line and branch of the sync tool and its modules. The `tests` workflow runs them as a
separate step, so the book's own suite stays at 279 tests.

## Scheduled Workflows

| Workflow | Needs |
|---|---|
| `weekly-profile-audit` (04:00 UTC Mondays) | Secrets `OPENROUTER_API_KEY` and `PROFILE_TEXT` (your profile text; `data/` is git-ignored) |
| `monthly-aeo-probe` (05:00 UTC on the 1st) | Secret `OPENROUTER_API_KEY`; variables `PROBE_NAME` and `PROBE_QUESTION` |
| `readme-stamp` | Nothing; run it by hand to add a "Last checked" date |
| `weekly-flywheel` (04:30 UTC Mondays) | Secrets `OPENROUTER_API_KEY` and `FLYWHEEL_BUNDLE` (your config and files as one JSON object); uploads the digest as an artifact |

Each workflow stops with a clear message if something it needs is missing.

## Layout

| Folder | Chapter | What it does |
|---|---|---|
| 01_positioning | 1 | Resume to positioning statement |
| 02_claude | 2 | Claude Code headless, Agent SDK, a skill, OpenCode notes |
| 03_gemini | 3 | Gemini API structured fit score, Google ADK pipeline, always-on agent notes |
| 04_signal | 4 | Profile audit |
| 05_proof | 5 | Case study writer |
| 06_seo | 6 | JSON-LD builder, AEO probe |
| 07_outreach | 7 | Inbox triage |
| 08_offer | 8 | Offer comparison |

## Privacy

Google's Gemini API terms say unpaid use, including AI Studio and the unpaid API quota, lets Google use your content to improve its products. There are exceptions (for example the EEA, Switzerland and the UK, and accounts tied to active Cloud billing), so read the current terms at https://ai.google.dev/terms. Redact your resume before sending it to a free tier. Use `ollama` to keep everything on your machine.

## Notes

Model IDs and CLI flags change. Override models in `.env`. Check each tool's current docs before relying on a flag.

License: MIT


## Verified Notes (November 2026)

- `claude --bare -p` needs `ANTHROPIC_API_KEY`; it does not use a subscription login. Source: https://code.claude.com/docs/en/headless
- The Agent SDK monthly credit was announced and then described as unavailable. Check https://support.claude.com/en/articles/15036540-use-the-claude-agent-sdk-with-your-claude-plan
- Gemini CLI stopped serving individual Google AI Pro, Ultra and free accounts on 18 June 2026. Use the Gemini API (`--provider gemini`) or Google's Antigravity CLI. Source: https://developers.google.com/gemini-code-assist/docs/deprecations/code-assist-individuals
- GitHub disables scheduled workflows in public repositories after 60 days without activity. Re-enable them in the Actions tab.
- Gemini structured output: Google's current page passes the schema under `config.response_format.text` (`mime_type` and `schema`), and its example model is `gemini-3.5-flash`. Source: https://ai.google.dev/gemini-api/docs/structured-output
- Antigravity CLI (`agy`): headless runs use `agy -p`, and you must sign in once interactively first. It still reads `GEMINI.md`, but `AGENTS.md` is recommended. Source: https://antigravity.google/docs/cli/headless
- Not confirmed: LiteLLM strings for OpenRouter or Ollama in ADK.
