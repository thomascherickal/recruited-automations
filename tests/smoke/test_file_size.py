"""The 100-line rule from AGENTS.md: every script file and every test file stays below 100 lines."""
import pytest

from conftest import ROOT

MAX_LINES = 99  # below 100
SCRIPT_TYPES = ("*.py", "*.sh", "*.ps1", "*.bat", "*.js", "*.ts")
SKIP = {".git", ".venv", "venv", "env", "node_modules", "__pycache__", "build", "dist", "drafts", "data"}


def script_files():
    for pattern in SCRIPT_TYPES:
        for path in ROOT.rglob(pattern):
            if not SKIP & set(path.relative_to(ROOT).parts):
                yield path


FILES = sorted(script_files())


def test_the_rule_finds_files():
    names = {p.relative_to(ROOT).as_posix() for p in FILES}
    assert {"recruited.py", "manuscript-tools/sync_editions.py", "tests/conftest.py", "tests/e2e/e2e_helpers.py"} <= names


@pytest.mark.parametrize("path", FILES, ids=lambda p: p.relative_to(ROOT).as_posix())
def test_file_is_below_100_lines(path):
    lines = len(path.read_text(encoding="utf-8").splitlines())
    assert lines <= MAX_LINES, f"{lines} lines: split it into modules (see AGENTS.md)"


def test_agents_md_states_the_rule():
    assert "below 100 lines" in (ROOT / "AGENTS.md").read_text(encoding="utf-8")
