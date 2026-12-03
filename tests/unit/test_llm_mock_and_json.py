"""Unit tests: llm.py mock provider and JSON extraction."""
import json
from typing import Optional

import pytest
from pydantic import BaseModel

import llm
from schemas import CaseStudy, FitScore, InboxVerdict, Positioning, ProfileAudit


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
