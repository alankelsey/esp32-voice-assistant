"""Tests for the weather keyword matcher (run: uv run --with pytest pytest -q tests)."""
import importlib.util
from pathlib import Path

import pytest

_spec = importlib.util.spec_from_file_location(
    "matcher", Path(__file__).parent.parent / "server/providers/intent/keyword/matcher.py")
matcher = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(matcher)
match = matcher.match_weather


@pytest.mark.parametrize("text,location,day", [
    ("What's the weather?", None, 0),
    ("What's the weather in Boise?", "Boise", 0),
    ("what's the weather like in boise idaho today", "boise idaho", 0),
    ("Is it going to snow tomorrow?", None, 1),
    ("Is it going to rain tomorrow in Portland, Oregon?", "Portland, Oregon", 1),
    ("Weather for tomorrow", None, 1),
    ("How cold is it outside?", None, 0),
    ("Is it hot today in Phoenix?", "Phoenix", 0),
    ("Do I need an umbrella?", None, 0),
    ("What's the temperature right now", None, 0),
    ("How windy is it in Chicago right now?", "Chicago", 0),
    ("What's the forecast for the weekend?", None, 0),
    ("What's the weather in the morning?", None, 0),
])
def test_weather_questions(text, location, day):
    assert match(text) == {"location": location, "day": day}


@pytest.mark.parametrize("text", [
    "Hi there!",
    "Tell me a fun fact about owls.",
    "What temperature should I cook chicken to?",
    "Play the song Here Comes the Rain Again",
    "Is coffee better hot or cold?",
    "Keep it cool, man.",
    "Who wrote Snow White?",
    "I have a fever, what should I do?",
    "",
])
def test_not_weather(text):
    assert match(text) is None
