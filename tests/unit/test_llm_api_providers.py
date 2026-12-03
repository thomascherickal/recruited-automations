"""Unit tests: llm.py Gemini, OpenRouter and Ollama providers."""
import types

import pytest

import config
import llm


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
