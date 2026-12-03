"""Unit tests: config."""
import builtins
import importlib

import config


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
