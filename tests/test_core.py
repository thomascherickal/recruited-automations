"""config.py, llm.py and schemas: the shared plumbing."""
import builtins
import importlib
import json
import subprocess
import sys
import types
from typing import Optional

import pytest
from pydantic import BaseModel

import config
import llm
from schemas import CaseStudy, FitScore, InboxVerdict, Positioning, ProfileAudit


# ---------- config ----------

def test_default_provider_is_openrouter(monkeypatch):
    monkeypatch.delenv("RECRUITED_PROVIDER", raising=False)
    assert config.default_provider() == "openrouter"


def test_default_provider_reads_env(monkeypatch):
    monkeypatch.setenv("RECRUITED_PROVIDER", "gemini")
    assert config.default_provider() == "gemini"


def test_model_overrides_from_env(monkeypatch):
    monkeypatch.setenv("GEMINI_MODEL", "gemini-test")
    try:
        assert importlib.reload(config).MODELS["gemini"] == "gemini-test"
    finally:
        monkeypatch.delenv("GEMINI_MODEL")
        importlib.reload(config)


def test_config_works_without_dotenv(monkeypatch):
    real_import = builtins.__import__

    def no_dotenv(name, *args, **kwargs):
        if name == "dotenv":
            raise ImportError("not installed")
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(builtins, "__import__", no_dotenv)
    try:
        assert importlib.reload(config).OPENROUTER_BASE_URL.startswith("https://")
    finally:
        monkeypatch.setattr(builtins, "__import__", real_import)
        importlib.reload(config)


# ---------- mock provider ----------

class Everything(BaseModel):
    s: str
    i: int
    b: bool
    f: float
    items: list[str]
    maybe: Optional[int]
    either: int | None
    other: dict


def test_mock_json_covers_every_field_type():
    data = json.loads(llm._mock_json(Everything))
    assert data == {"s": "mock", "i": 7, "b": True, "f": 0.5, "items": ["mock"],
                    "maybe": 7, "either": 7, "other": "mock"}


def test_mock_provider_returns_text():
    assert llm.call("hello", provider="mock") == "mock reply"


@pytest.mark.parametrize("schema", [Positioning, FitScore, ProfileAudit, CaseStudy, InboxVerdict])
def test_call_json_validates_every_schema(schema):
    assert isinstance(llm.call_json("go", schema, provider="mock"), schema)


def test_unknown_provider_raises():
    with pytest.raises(ValueError, match="Unknown provider"):
        llm.call("hello", provider="nope")


def test_default_provider_used_when_none(monkeypatch):
    monkeypatch.setenv("RECRUITED_PROVIDER", "mock")
    assert llm.call("hello") == "mock reply"


# ---------- JSON extraction ----------

def test_extract_json_strips_chatter_and_fences():
    text = 'Sure! ```json\n{"a": {"b": 1}}\n``` Hope that helps.'
    assert json.loads(llm._extract_json(text)) == {"a": {"b": 1}}


def test_extract_json_returns_text_when_no_object():
    assert llm._extract_json("no json here") == "no json here"


def test_call_json_rejects_bad_reply(monkeypatch):
    monkeypatch.setattr(llm, "call", lambda *a, **k: "not json")
    with pytest.raises(Exception):
        llm.call_json("go", FitScore, provider="mock")


# ---------- claude ----------

def test_claude_builds_full_command(monkeypatch):
    seen = {}

    def fake_run(cmd, **kwargs):
        seen["cmd"] = cmd
        assert kwargs["check"] is True
        return types.SimpleNamespace(stdout=json.dumps({"result": "done"}))

    monkeypatch.setattr(subprocess, "run", fake_run)
    assert llm.call("p", provider="claude", system="sys", model="opus") == "done"
    assert seen["cmd"] == ["claude", "-p", "p", "--output-format", "json",
                           "--model", "opus", "--append-system-prompt", "sys"]


def test_claude_minimal_command(monkeypatch):
    seen = {}

    def fake_run(cmd, **kwargs):
        seen["cmd"] = cmd
        return types.SimpleNamespace(stdout='{"result": "ok"}')

    monkeypatch.setattr(subprocess, "run", fake_run)
    monkeypatch.setitem(config.MODELS, "claude", "")
    assert llm.call("p", provider="claude") == "ok"
    assert seen["cmd"] == ["claude", "-p", "p", "--output-format", "json"]


# ---------- gemini ----------

@pytest.fixture
def fake_genai(fake_module):
    calls = []

    class Models:
        def generate_content(self, model, contents, config):
            calls.append((model, contents, config))
            return types.SimpleNamespace(text="gemini says hi")

    class Client:
        def __init__(self):
            self.models = Models()

    fake_module("google.genai", Client=Client)
    return calls


def test_gemini_with_system(fake_genai):
    assert llm.call("p", provider="gemini", system="be brief", model="g-1") == "gemini says hi"
    assert fake_genai == [("g-1", "p", {"system_instruction": "be brief"})]


def test_gemini_without_system_uses_default_model(fake_genai):
    llm.call("p", provider="gemini")
    assert fake_genai == [(config.MODELS["gemini"], "p", None)]


# ---------- openrouter and ollama ----------

@pytest.fixture
def fake_openai(fake_module):
    calls = []

    class Completions:
        def create(self, model, messages):
            calls[-1].update(model=model, messages=messages)
            msg = types.SimpleNamespace(content="openai-compatible reply")
            return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)])

    class OpenAI:
        def __init__(self, base_url, api_key):
            calls.append({"base_url": base_url, "api_key": api_key})
            self.chat = types.SimpleNamespace(completions=Completions())

    fake_module("openai", OpenAI=OpenAI)
    return calls


def test_openrouter_needs_key(monkeypatch, fake_openai):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="OPENROUTER_API_KEY"):
        llm.call("p", provider="openrouter")
    assert fake_openai == []


def test_openrouter_call(monkeypatch, fake_openai):
    monkeypatch.setenv("OPENROUTER_API_KEY", "sk-test")
    assert llm.call("p", provider="openrouter", system="sys") == "openai-compatible reply"
    call = fake_openai[0]
    assert call["base_url"] == config.OPENROUTER_BASE_URL and call["api_key"] == "sk-test"
    assert call["messages"] == [{"role": "system", "content": "sys"}, {"role": "user", "content": "p"}]


def test_ollama_call(fake_openai):
    assert llm.call("p", provider="ollama", model="llama-test") == "openai-compatible reply"
    call = fake_openai[0]
    assert call["base_url"] == config.OLLAMA_BASE_URL and call["api_key"] == "ollama"
    assert call["model"] == "llama-test"
    assert call["messages"] == [{"role": "user", "content": "p"}]
