"""Tests for the web-search keyword matcher."""
import importlib.util
from pathlib import Path

import pytest

_spec = importlib.util.spec_from_file_location(
    "matcher", Path(__file__).parent.parent / "server/providers/intent/keyword/matcher.py")
matcher = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(matcher)


@pytest.mark.parametrize("text", [
    "Search for the best pizza in Boise",
    "Look up when the next eclipse is",
    "Who won the most recent Super Bowl?",
    "Who won the Broncos game last night?",
    "What's the score of the Jazz game?",
    "What time does Costco close today?",
    "Is Home Depot open now?",
    "How much does a Tesla Model 3 cost?",
    "What's the price of bitcoin",
    "What's the latest news?",
    "Any headlines today?",
    "What's happening in Boise this week?",
    "When is the next full moon?",
    "Google how tall the Space Needle is",
])
def test_search_questions(text):
    assert matcher.match_search(text) is True


@pytest.mark.parametrize("text", [
    "What's the weather this weekend?",        # weather wins
    "Is it going to snow tomorrow?",
    "Why is the sky blue?",
    "Tell me a fun fact about owls.",
    "Hi there!",
    "Remember that my favorite food is enchiladas.",
    "Set a timer for ten minutes",
    "What's your name?",
    "Who is Neil Armstrong?",
    "",
])
def test_not_search(text):
    assert matcher.match_search(text) is False
