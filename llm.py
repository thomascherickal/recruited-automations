"""One function, four real providers plus an offline mock. Every chapter script calls call() or call_json()."""
import json
import os
import shutil
import subprocess
import types
import typing

import config

PROVIDERS = ("claude", "gemini", "openrouter", "ollama", "mock")


def _mock_value(annotation):
    origin = typing.get_origin(annotation)
    if annotation is str:
        return "mock"
    if annotation is int:
        return 7
    if annotation is bool:
        return True
    if annotation is float:
        return 0.5
    if origin in (list, typing.List):
        return ["mock"]
    if origin in (typing.Union, types.UnionType):
        return _mock_value(typing.get_args(annotation)[0])
    return "mock"


def _mock_json(schema) -> str:
    return json.dumps({n: _mock_value(f.annotation) for n, f in schema.model_fields.items()})


def claude_bin():
    """Full path to the Claude Code CLI. On Windows this finds the npm `claude.cmd` shim,
    which subprocess cannot start from the bare name."""
    return shutil.which("claude") or "claude"


def _claude(prompt, system, model):
    cmd = [claude_bin(), "-p", prompt, "--output-format", "json"]
    if model:
        cmd += ["--model", model]
    if system:
        cmd += ["--append-system-prompt", system]
    out = subprocess.run(cmd, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)["result"]


def _gemini(prompt, system, model):
    from google import genai
    client = genai.Client()  # reads GEMINI_API_KEY
    cfg = {"system_instruction": system} if system else None
    return client.models.generate_content(model=model, contents=prompt, config=cfg).text


def _openai_compatible(prompt, system, model, base_url, api_key):
    from openai import OpenAI
    client = OpenAI(base_url=base_url, api_key=api_key)
    messages = ([{"role": "system", "content": system}] if system else []) + [
        {"role": "user", "content": prompt}
    ]
    reply = client.chat.completions.create(model=model, messages=messages)
    return reply.choices[0].message.content


def call(prompt, provider=None, system=None, model=None, schema=None):
    provider = provider or config.default_provider()
    if provider not in PROVIDERS:
        raise ValueError(f"Unknown provider {provider!r}. Choose from {PROVIDERS}.")
    model = model or config.MODELS.get(provider, "")
    if provider == "mock":
        return _mock_json(schema) if schema else "mock reply"
    if provider == "claude":
        return _claude(prompt, system, model)
    if provider == "gemini":
        return _gemini(prompt, system, model)
    if provider == "openrouter":
        key = os.getenv("OPENROUTER_API_KEY")
        if not key:
            raise RuntimeError("OPENROUTER_API_KEY is not set. Add it to .env or use --provider mock.")
        return _openai_compatible(prompt, system, model, config.OPENROUTER_BASE_URL, key)
    return _openai_compatible(prompt, system, model, config.OLLAMA_BASE_URL, "ollama")


def _extract_json(text: str) -> str:
    start, end = text.find("{"), text.rfind("}")
    return text[start:end + 1] if start != -1 and end != -1 else text


def call_json(prompt, schema, provider=None, system=None, model=None):
    hint = "Reply with one JSON object only. Fields: " + ", ".join(schema.model_fields)
    text = call(f"{prompt}\n\n{hint}", provider, system, model, schema=schema)
    return schema.model_validate_json(_extract_json(text))
