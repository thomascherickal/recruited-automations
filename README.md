# recruited-automations

Companion code for **The Inbound Recruiter Blueprint: How to Make Recruiters Chase You (RECRUITED)** by Thomas Cherickal, Generative AI Consultant, The Digital Futurist (2020-present).

Book: thomascherickal.com and thomascherickal.github.io

## Quick Start

    git clone https://github.com/thomascherickal/recruited-automations
    cd recruited-automations
    pip install -r requirements.txt
    cp .env.example .env      # add one key; OpenRouter's free router costs nothing
    pytest                    # runs offline with a mock provider
    python 01_positioning/extract_positioning.py data/resume.txt

## One Switch

Every script calls `llm.call()`. Pick the engine with `--provider` or `RECRUITED_PROVIDER`: `claude`, `gemini`, `openrouter` (default, free router), `ollama` (local), or `mock` (tests).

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
- Not confirmed: the Gemini `response_schema` syntax against the current reference, and LiteLLM strings for OpenRouter or Ollama in ADK.
