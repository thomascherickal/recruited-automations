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
| 2 | `02_claude/guarded_agent.py` | A tool-using agent with a sandbox, an allowlist, a step cap and an audit log, on any provider |
| 3 | `03_gemini/radar_pipeline.py` | Scout, Analyst, Writer and Reviewer stages over a saved job feed; approved drafts wait in a queue |
| 4 | `04_signal/headline_lint.py` | Checks the 220-character limit, keywords in the first 60 characters, clichés and proof |
| 5 | `05_proof/fact_guard.py` | Flags any number in a draft that your own notes do not contain |
| 6 | `06_seo/identity_check.py`, `06_seo/llms_txt.py` | Finds name, title and location mismatches; writes llms.txt |
| 7 | `07_outreach/followups.py`, `07_outreach/scam_check.py` | Day 3, 7 and 14 follow-ups with a calendar export; fake-job warning signs |
| 8 | `08_offer/band.py`, `08_offer/offer_score.py` | Salary band and anchor from several sources; offers scored on discounted money plus your ratings |
| All | `recruited.py` | The weekly Flywheel Run and a setup doctor |

## Tests

`pytest` runs 193 offline tests and fails if line or branch coverage drops below 100%. No keys, no network: model providers, the `claude` CLI, the Agent SDK and Google ADK are replaced with stand-ins, and every model call uses the mock provider.

| Suite | Folder | Tests | What it proves |
|---|---|---|---|
| Unit | `tests/unit` | 51 | Each function and provider adapter in isolation |
| Smoke | `tests/smoke` | 44 | Every module imports and every command prints its help |
| Functional | `tests/functional` | 62 | Every feature does what its chapter says |
| Integration | `tests/integration` | 14 | Modules working together, including the full Flywheel Run |
| Regression | `tests/regression` | 11 | Fixed bugs stay fixed; golden outputs do not drift |
| End-to-end | `tests/e2e` | 11 | Real subprocess runs of the tools, exactly as you type them |

Run one suite with `pytest -m smoke` (or `unit`, `functional`, `integration`, `regression`, `e2e`). The `tests` workflow runs them in that order on every push.

## Keeping the Dark-Mode Manuscript in Sync

The manuscript comes in three Word editions: KDP print, light mode and dark mode. Edit only the
light-mode file. `manuscript-tools/sync_dark.py` rebuilds the dark-mode file from it, changing colours only,
never your text or layout. It needs Python 3.10 or newer and nothing else.

    cd manuscript-tools
    python sync_dark.py RECRUITED-light-mode-manuscript.docx -o RECRUITED-dark-mode-manuscript.docx
    python sync_dark.py RECRUITED-light-mode-manuscript.docx -o RECRUITED-dark-mode-manuscript.docx --watch
    python sync_dark.py RECRUITED-light-mode-manuscript.docx --check

- The first command syncs once. Without `-o`, the output name is the input name with "light" replaced by "dark".
- `--watch` keeps running and re-syncs every time you save in Word. Press Ctrl+C to stop it.
- `--check` prints a contrast report and exits with code 1 if any colour is below target.
- Keep `palette.py` in the same folder as `sync_dark.py`.

### Colours and Contrast

Every text colour reaches at least 7:1 contrast (WCAG AAA) on its page, on screen and on white paper.
Table lines reach at least 3:1. `palette.py` holds the colours and `--check` recomputes every figure.

| Role | Light mode | Dark mode |
|---|---|---|
| Page | FBF8F1 | 0A0A0A |
| Body text | 1C1C1C | ECE6D6 |
| Muted text (bylines, running heads, page numbers) | 55503F | C4BBA5 |
| Title and chapter headings | 5C4300 | E6C972 |
| Section headings | 6B5010 | C9A84C |
| Links (underlined) | 6E5000 | FFD700 |
| Inline code | 5E4508 | F0DEA8 |
| Code blocks | 242424 on F2ECDD | E8E2D2 on 1A1A1A |
| Table lines | 9C7F35 | C9A84C |

### Your Own Edits

- Text you colour yourself keeps its hue and is lightened in the dark edition until it reads at 7:1 on black.
- Cell and paragraph shading is darkened until light text on it reads at 7:1.
- Word theme-colour links are removed from recoloured items, so the new colour sticks.
- Word highlights switch to their dark versions, for example yellow to dark yellow.
- `--check` warns you about any colour you added that is below 7:1 on the light page, so you can fix it there.

### Printing

- **Light mode** prints as dark text on white paper, because Word skips the ivory page colour by default.
  Every colour above still passes 7:1 on white.
- **Dark mode** prints dark. Word does not print page colour by default, so the tool also places a full-page
  dark panel behind the text in every page header, and headers do print. Pages stay dark on paper, in PDF
  exports and in other viewers. It uses a lot of ink, so the light edition is the better choice for paper.
- **KDP print** is its own black-on-white edition, with links in 6E5000, underlined.

### Tests

    cd manuscript-tools
    python -m pytest -q -p no:cacheprovider -o addopts="" --cov=. --cov-config=.coveragerc --cov-fail-under=100

13 tests cover every line and branch of the sync tool. The `tests` workflow runs them as a separate step,
so the book's own suite stays at 193 tests.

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
