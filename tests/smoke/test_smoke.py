"""Smoke tests: every module imports, and every command-line tool starts and prints help."""
import pytest

from conftest import ROOT, load

# as_posix(): the names below use forward slashes, so the filters match on Windows too
SCRIPTS = sorted(p.relative_to(ROOT).as_posix() for p in ROOT.glob("0*/**/*.py")) + ["recruited.py", "flywheel.py"]
OPTIONAL = {"02_claude/agent_sdk_example.py", "03_gemini/adk_radar/agent.py"}  # need extra SDKs
CLIS = [s for s in SCRIPTS if s not in OPTIONAL and "__main__" in (ROOT / s).read_text()]


def test_every_script_is_listed():
    assert len(SCRIPTS) >= 20 and "recruited.py" in CLIS
    assert OPTIONAL <= set(SCRIPTS)  # fails if a separator mismatch hides the optional scripts


@pytest.mark.parametrize("rel", [s for s in SCRIPTS if s not in OPTIONAL])
def test_imports(rel):
    assert load(rel) is not None


@pytest.mark.parametrize("rel", CLIS)
def test_help_starts(rel, run_cli):
    with pytest.raises(SystemExit) as stop:
        run_cli(rel, "--help")
    assert stop.value.code == 0


def test_core_imports():
    import config, llm, schemas, textutil  # noqa: F401,E401
    assert llm.PROVIDERS[-1] == "mock"


def test_mock_provider_answers():
    import llm
    assert llm.call("ping", provider="mock") == "mock reply"
