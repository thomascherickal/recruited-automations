"""Shared helpers. Every test is offline: no keys, no network, no model calls."""
import importlib.util
import pathlib
import runpy
import sys
import types

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def load(rel):
    """Import a chapter script by path (the folder names start with digits)."""
    path = ROOT / rel
    spec = importlib.util.spec_from_file_location(path.stem, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def run_cli(monkeypatch, capsys):
    """Run a script as if from the shell and return what it printed."""
    def _run(rel, *args):
        monkeypatch.setattr(sys, "argv", [rel, *map(str, args)])
        runpy.run_path(str(ROOT / rel), run_name="__main__")
        return capsys.readouterr().out
    return _run


@pytest.fixture
def fake_module(monkeypatch):
    """Install a stand-in module (and any parent packages) in sys.modules."""
    def _install(name, **attrs):
        parts = name.split(".")
        for i in range(1, len(parts)):
            parent = ".".join(parts[:i])
            if parent not in sys.modules:
                pkg = types.ModuleType(parent)
                pkg.__path__ = []
                monkeypatch.setitem(sys.modules, parent, pkg)
        mod = types.ModuleType(name)
        for k, v in attrs.items():
            setattr(mod, k, v)
        monkeypatch.setitem(sys.modules, name, mod)
        if len(parts) > 1:
            monkeypatch.setattr(sys.modules[".".join(parts[:-1])], parts[-1], mod, raising=False)
        return mod
    return _install


SUITES = ("unit", "smoke", "functional", "integration", "regression", "e2e")


def pytest_collection_modifyitems(items):
    """Mark every test with its suite, taken from its folder, so `pytest -m smoke` works."""
    for item in items:
        suite = pathlib.Path(str(item.fspath)).parent.name
        if suite in SUITES:
            item.add_marker(getattr(pytest.mark, suite))


EXAMPLES = ROOT / "examples"


def scripted(*replies):
    """A stand-in model that returns `replies` in order and remembers every prompt."""
    replies, prompts = list(replies), []

    def model(prompt):
        prompts.append(prompt)
        return replies.pop(0)
    model.prompts = prompts
    return model


@pytest.fixture
def box(tmp_path):
    """A small sandbox folder for the Guarded Agent, with one nested file."""
    (tmp_path / "jd.txt").write_text("We need Kubernetes and Python.")
    (tmp_path / "notes").mkdir()
    (tmp_path / "notes" / "p.txt").write_text("Migrated services to Kubernetes.")
    return tmp_path


@pytest.fixture
def text_file(tmp_path):
    """Write a text file into the test's own temporary folder and return its path."""
    def _make(name, body):
        path = tmp_path / name
        path.write_text(body)
        return path
    return _make
