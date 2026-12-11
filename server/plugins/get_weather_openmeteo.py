"""get_weather via Open-Meteo (no API key), in °F / mph, spoken directly (no LLM).

Registers under the tool name "get_weather". The plugin loader imports modules
alphabetically, so this file (get_weather_openmeteo) loads after upstream's
QWeather get_weather and replaces it in the registry.
"""
import httpx
from config.logger import setup_logging
from plugins_func.register import register_function, ToolType, ActionResponse, Action

TAG = __name__
logger = setup_logging()

DEFAULT_NAME = "Nampa, Idaho"
DEFAULT_LAT, DEFAULT_LON = 43.54, -116.56

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

# WMO weather interpretation codes -> short spoken phrases
WMO = {
    0: "clear", 1: "mostly clear", 2: "partly cloudy", 3: "overcast",
    45: "foggy", 48: "foggy with rime",
    51: "light drizzle", 53: "drizzle", 55: "heavy drizzle",
    56: "freezing drizzle", 57: "heavy freezing drizzle",
    61: "light rain", 63: "rain", 65: "heavy rain",
    66: "freezing rain", 67: "heavy freezing rain",
    71: "light snow", 73: "snow", 75: "heavy snow", 77: "snow grains",
    80: "light showers", 81: "showers", 82: "heavy showers",
    85: "snow showers", 86: "heavy snow showers",
    95: "thunderstorms", 96: "thunderstorms with hail", 99: "severe thunderstorms with hail",
}

GET_WEATHER_FUNCTION_DESC = {
    "type": "function",
    "function": {
        "name": "get_weather",
        "description": (
            "Get the current weather and today's high and low. Call this whenever the user "
            "asks about weather, temperature, rain, snow or wind. If the user names a place, "
            "pass it as location; otherwise omit location to use the default (Nampa, Idaho)."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string",
                    "description": "City name, optionally with state or country, e.g. 'Boise' or 'Portland, Oregon'.",
                },
                "when": {
                    "type": "string",
                    "enum": ["now", "tonight", "tomorrow", "weekend", "week",
                             "monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"],
                    "description": "Which forecast: now/today (default), tonight, tomorrow, the weekend, the week ahead, or a weekday.",
                },
                "day": {
                    "type": "integer",
                    "description": "Deprecated: 1 means tomorrow. Use when.",
                },
            },
            "required": [],
        },
    },
}


def _geocode(client: httpx.Client, location: str):
    city, _, region = (p.strip() for p in location.partition(","))
    r = client.get(GEOCODE_URL, params={"name": city, "count": 10, "language": "en", "format": "json"})
    r.raise_for_status()
    results = r.json().get("results") or []
    if not results:
        return None
    if region:  # prefer a match on state/country when the user gave one
        rl = region.lower()
        for res in results:
            if rl in (res.get("admin1", "").lower(), res.get("country", "").lower(), res.get("country_code", "").lower()):
                return res
    # otherwise prefer US results (the household is in Idaho), then the most populous
    us = [res for res in results if res.get("country_code") == "US"]
    return (us or results)[0]


WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")


def _day_index(dates: list, weekday: str) -> int | None:
    """Index of the next date (today included) that falls on weekday, within the forecast."""
    import datetime as _dt
    for i, d in enumerate(dates):
        if WEEKDAYS[_dt.date.fromisoformat(d).weekday()] == weekday:
            return i
    return None


def _day_phrase(daily: dict, i: int) -> str:
    """'partly cloudy, a high of 44 and a low of 30, 60 percent chance of rain or snow'."""
    sky = WMO.get(daily["weather_code"][i], "mixed conditions")
    hi, lo = round(daily["temperature_2m_max"][i]), round(daily["temperature_2m_min"][i])
    rain = (daily.get("precipitation_probability_max") or [None] * (i + 1))[i]
    chance = f", {rain} percent chance of rain or snow" if rain and rain >= 20 else ""
    return f"{sky}, a high of {hi} and a low of {lo}{chance}"


def spoken_report(name: str, current: dict, daily: dict, when: str = "now") -> str:
    """One or two plain sentences for the speaker (no symbols, so TTS reads them cleanly)."""
    import datetime as _dt
    dates = daily.get("time", [])
    if when == "tonight":
        sky = WMO.get(daily["weather_code"][0], "mixed conditions")
        return f"Tonight in {name}: {sky}, with a low of {round(daily['temperature_2m_min'][0])} degrees."
    if when == "tomorrow":
        return f"Tomorrow in {name}: {_day_phrase(daily, 1)}."
    if when == "weekend":
        sat, sun = _day_index(dates, "saturday"), _day_index(dates, "sunday")
        if sun is not None and (sat is None or sun < sat):   # today is Sunday: only Sunday is left
            sat = None
        parts = [f"{d.capitalize()}, {_day_phrase(daily, i)}" for i, d in ((sat, "saturday"), (sun, "sunday")) if i is not None]
        return f"This weekend in {name}: " + "; ".join(parts) + "."
    if when == "week":
        parts = []
        for i in range(min(5, len(dates))):
            day = "Today" if i == 0 else WEEKDAYS[_dt.date.fromisoformat(dates[i]).weekday()].capitalize()
            sky = WMO.get(daily["weather_code"][i], "mixed conditions")
            parts.append(f"{day} {round(daily['temperature_2m_max'][i])} and {sky}")
        return f"The next few days in {name}: " + ", ".join(parts) + "."
    if when in WEEKDAYS:
        i = _day_index(dates, when)
        if i is None:
            return f"I don't have a forecast for {when.capitalize()} yet."
        label = "Today" if i == 0 else when.capitalize()
        return f"{label} in {name}: {_day_phrase(daily, i)}."
    hi, lo = round(daily["temperature_2m_max"][0]), round(daily["temperature_2m_min"][0])
    sky = WMO.get(current["weather_code"], "unknown conditions")
    return (
        f"Right now in {name} it's {round(current['temperature_2m'])} degrees and {sky}, "
        f"with wind at {round(current['wind_speed_10m'])} miles per hour. "
        f"Today's high is {hi} and the low is {lo}."
    )


def weather_report(location: str = None, when: str = "now") -> str:
    with httpx.Client(timeout=10) as client:
        if location and location.strip():
            place = _geocode(client, location)
            if not place:
                return f"Sorry, I couldn't find a place called {location}."
            name = ", ".join(x for x in (place.get("name"), place.get("admin1")) if x)
            lat, lon = place["latitude"], place["longitude"]
        else:
            name, lat, lon = DEFAULT_NAME, DEFAULT_LAT, DEFAULT_LON

        r = client.get(FORECAST_URL, params={
            "latitude": lat, "longitude": lon,
            "current": "temperature_2m,weather_code,wind_speed_10m",
            "daily": "temperature_2m_max,temperature_2m_min,weather_code,precipitation_probability_max",
            "temperature_unit": "fahrenheit", "wind_speed_unit": "mph",
            "timezone": "auto", "forecast_days": 7,
        })
        r.raise_for_status()
        d = r.json()
    return spoken_report(name, d["current"], d["daily"], when)


@register_function("get_weather", GET_WEATHER_FUNCTION_DESC, ToolType.WAIT)
def get_weather(location: str = None, when: str = "now", day: int = 0):
    # The sentence is spoken as is (Action.RESPONSE): no LLM rewords or invents the numbers.
    try:
        if day == 1 and when == "now":
            when = "tomorrow"
        report = weather_report(location, (when or "now").lower())
    except Exception as e:
        logger.bind(tag=TAG).error(f"Open-Meteo request failed: {e}")
        report = "Sorry, I can't reach the weather service right now."
    logger.bind(tag=TAG).info(report)
    return ActionResponse(Action.RESPONSE, report, report)
