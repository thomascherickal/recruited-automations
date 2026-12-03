# AGENTS.md

Instructions for any coding agent (Claude Code, Codex, Gemini CLI, Copilot and others) working in this repository.
Humans should follow them too.

## The 100-Line Rule

**Every script file and every test file stays below 100 lines (99 at most).** This covers every `.py`, `.sh`,
`.ps1`, `.bat`, `.js` and `.ts` file, including test files, test helpers such as `conftest.py` and
`tests/e2e/e2e_helpers.py`, and everything in `manuscript-tools/`.

- When a file would reach 100 lines, split it into modules by responsibility before adding more. Do not squeeze
  lines together, drop docstrings or remove tests to stay under the limit.
- A chapter script keeps its name and its command-line interface. Move helpers into a sibling module in the same
  folder (for example `02_claude/agent_tools.py` next to `guarded_agent.py`) and import them, so every command in
  the book still works.
- Split test files by chapter or by module. Shared fixtures and helpers go in `conftest.py`, or in a helper module
  next to the tests (as `tests/e2e/e2e_helpers.py` does) when `conftest.py` is near the limit.
- `tests/smoke/test_file_size.py` enforces the rule, so the `tests` workflow fails when a file is too long.

## Works on Windows, macOS, Linux and ChromeOS

The test suites run on Windows, macOS and Linux in CI. ChromeOS runs them in its Linux container.

- Use `pathlib`. When a path is shown to a user, a model or a test, use `.as_posix()` so it has forward slashes everywhere.
- Open text files with `encoding="utf-8"`.
- Start external programs through `shutil.which(...)` (Windows needs it to find `claude.cmd`), pass a list of
  arguments, and never use `shell=True`.
- Replace files with `os.replace`, which overwrites in one step on every OS.
- Do not rely on an exception that only one OS raises. For example, Windows raises `PermissionError` when you
  read a folder, so check `is_dir()` first.
- When you fix a bug that shows up on only one OS, add a regression test that reproduces that OS's behaviour on all
  of them (see `tests/regression/test_cross_platform.py`).

## Tests

    pytest                                   # every suite, with the 100% line and branch coverage gate
    pytest -m smoke                          # or unit, functional, integration, regression, e2e
    cd manuscript-tools && python -m pytest -q -p no:cacheprovider -o addopts="" --cov=. --cov-config=.coveragerc --cov-fail-under=100

- Coverage must stay at 100% for lines and branches, in the main suite and in `manuscript-tools/`.
- Tests are offline: no API keys, no network, no real model calls. Use the `mock` provider or a scripted `model_fn`.
- Put each test in the folder of its suite. `conftest.py` marks it with that suite automatically.

## Writing

- Prose in this repository uses hyphens, never em dashes.
- The scripts draft and remind. They never send, post or apply on the user's behalf.
