"""Tests for the spoken weather sentences (no network: a fixed forecast). Run: uv run --with pytest --with httpx pytest -q tests"""
import sys
import types
from pathlib import Path

import pytest

for m in ["config", "config.logger", "plugins_func", "plugins_func.register"]:
    sys.modules.setdefault(m, types.ModuleType(m))
sys.modules["config.logger"].setup_logging = lambda: types.SimpleNamespace(bind=lambda **k: None)
_r = sys.modules["plugins_func.register"]
_r.register_function = lambda *a: (lambda f: f)
_r.ToolType = types.SimpleNamespace(WAIT=1)
_r.Action = types.SimpleNamespace(RESPONSE="RESPONSE")
_r.ActionResponse = lambda *a: a
sys.path.insert(0, str(Path(__file__).parent.parent / "server/plugins"))
import get_weather_openmeteo as w  # noqa: E402

# Thursday 2026-12-10 through Wednesday 2026-12-16
DAILY = {
    "time": ["2026-12-10", "2026-12-11", "2026-12-12", "2026-12-13", "2026-12-14", "2026-12-15", "2026-12-16"],
    "temperature_2m_max": [46.2, 44, 40.6, 38, 41, 43, 45],
    "temperature_2m_min": [33, 30, 28, 27.4, 29, 31, 32],
    "weather_code": [0, 2, 3, 71, 3, 1, 0],
    "precipitation_probability_max": [0, 5, 10, 60, 15, 0, 0],
}
CUR = {"temperature_2m": 35.4, "weather_code": 0, "wind_speed_10m": 6}


def say(when, daily=DAILY):
    return w.spoken_report("Nampa, Idaho", CUR, daily, when)


def test_now():
    assert say("now") == ("Right now in Nampa, Idaho it's 35 degrees and clear, with wind at 6 miles per hour. "
                          "Today's high is 46 and the low is 33.")


def test_tonight_and_tomorrow():
    assert say("tonight") == "Tonight in Nampa, Idaho: clear, with a low of 33 degrees."
    assert say("tomorrow") == "Tomorrow in Nampa, Idaho: partly cloudy, a high of 44 and a low of 30."


def test_weekend_from_a_thursday():
    assert say("weekend") == ("This weekend in Nampa, Idaho: Saturday, overcast, a high of 41 and a low of 28; "
                              "Sunday, light snow, a high of 38 and a low of 27, 60 percent chance of rain or snow.")


def test_weekend_on_a_sunday_is_only_today():
    sunday = {k: v[3:] for k, v in DAILY.items()}
    assert say("weekend", sunday).startswith("This weekend in Nampa, Idaho: Sunday, light snow")
    assert "Saturday" not in say("weekend", sunday)


def test_weekday():
    assert say("sunday") == "Sunday in Nampa, Idaho: light snow, a high of 38 and a low of 27, 60 percent chance of rain or snow."
    assert say("thursday").startswith("Today in Nampa, Idaho: clear")


def test_week():
    assert say("week") == ("The next few days in Nampa, Idaho: Today 46 and clear, Friday 44 and partly cloudy, "
                           "Saturday 41 and overcast, Sunday 38 and light snow, Monday 41 and overcast.")


@pytest.mark.parametrize("when", ["now", "tonight", "tomorrow", "weekend", "week", "monday", "saturday"])
def test_no_symbols_for_tts(when):
    text = say(when)
    assert "°" not in text and "mph" not in text and "None" not in text
