"""Tests for the weather keyword matcher (run: uv run --with pytest pytest -q tests)."""
import importlib.util
from pathlib import Path

import pytest

_spec = importlib.util.spec_from_file_location(
    "matcher", Path(__file__).parent.parent / "server/providers/intent/keyword/matcher.py")
matcher = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(matcher)
match = matcher.match_weather


@pytest.mark.parametrize("text,location,when", [
    ("What's the weather?", None, "now"),
    ("What's the weather in Boise?", "Boise", "now"),
    ("what's the weather like in boise idaho today", "boise idaho", "now"),
    ("Is it going to snow tomorrow?", None, "tomorrow"),
    ("Is it going to rain tomorrow in Portland, Oregon?", "Portland, Oregon", "tomorrow"),
    ("Weather for tomorrow", None, "tomorrow"),
    ("How cold is it outside?", None, "now"),
    ("Is it hot today in Phoenix?", "Phoenix", "now"),
    ("Do I need an umbrella?", None, "now"),
    ("What's the temperature right now", None, "now"),
    ("How windy is it in Chicago right now?", "Chicago", "now"),
    ("What's the forecast for the weekend?", None, "weekend"),
    ("What's the weather in the morning?", None, "now"),
    ("What's the weather this weekend?", None, "weekend"),
    ("What's the weather going to be like this weekend in Boise?", "Boise", "weekend"),
    ("What's the weather in Boise this weekend?", "Boise", "weekend"),
    ("Will it rain on Saturday?", None, "saturday"),
    ("What's the weather in McCall on Sunday?", "McCall", "sunday"),
    ("What's the forecast for Tuesday in Twin Falls", "Twin Falls", "tuesday"),
    ("Is it going to be cold this weekend?", None, "weekend"),
    ("What's the weather this week?", None, "week"),
    ("What's the forecast for the next few days?", None, "week"),
    ("Is it going to snow tonight?", None, "tonight"),
    ("What's the weather for Boise in the morning?", "Boise", "now"),
    ("Weather at the coast in Oregon this week", "Oregon", "week"),
])
def test_weather_questions(text, location, when):
    assert match(text) == {"location": location, "when": when}


@pytest.mark.parametrize("text", [
    "Hi there!",
    "Tell me a fun fact about owls.",
    "What temperature should I cook chicken to?",
    "Play the song Here Comes the Rain Again",
    "Is coffee better hot or cold?",
    "Keep it cool, man.",
    "Who wrote Snow White?",
    "I have a fever, what should I do?",
    "What are we doing this weekend?",
    "Remind me about Saturday's party.",
    "",
])
def test_not_weather(text):
    assert match(text) is None
