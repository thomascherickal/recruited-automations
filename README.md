# recruited-automations

Companion code for **The Inbound Recruiter Blueprint: How to Make Recruiters Chase You (RECRUITED)** by Thomas Cherickal, Generative AI Consultant, The Digital Futurist (2020-present).

Book: thomascherickal.com and thomascherickal.github.io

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

## Tests

`pytest` runs 51 offline tests with branch coverage and fails if coverage drops below 100%. No keys, no network: the model providers, the `claude` CLI, the Agent SDK and Google ADK are replaced with stand-ins. The `tests` workflow runs the same command on every push.

## Scheduled Workflows

| Workflow | Needs |
|---|---|
| `weekly-profile-audit` (04:00 UTC Mondays) | Secrets `OPENROUTER_API_KEY` and `PROFILE_TEXT` (your profile text; `data/` is git-ignored) |
| `monthly-aeo-probe` (05:00 UTC on the 1st) | Secret `OPENROUTER_API_KEY`; variables `PROBE_NAME` and `PROBE_QUESTION` |
| `readme-stamp` | Nothing; run it by hand to add a "Last checked" date |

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
