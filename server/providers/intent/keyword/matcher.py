"""Pure keyword matcher for weather questions (no xiaozhi imports, so it can be unit-tested).

match_weather(text) -> {"location": str | None, "day": 0 | 1} for a weather question, else None.
"""
import re

# Words that only mean weather.
STRONG = re.compile(
    r"\b(weather|forecast|temperature|temp|rain(?:ing|y)?|snow(?:ing|y)?|wind(?:y)?|sunny|cloudy|"
    r"overcast|storm(?:s|y)?|thunder\w*|umbrella|drizzl\w*|sleet|hail|fog(?:gy)?|humid(?:ity)?)\b",
    re.I,
)
# Words that mean weather only next to an outdoor/time word: "how cold is it outside", "is it hot today".
FEEL = re.compile(r"\b(cold|hot|warm|chilly|freezing|cool)\b", re.I)
FEEL_CONTEXT = re.compile(r"\b(outside|out there|today|tomorrow|tonight|this (?:morning|afternoon|evening))\b|\bis it\b|\bwill it\b", re.I)
# Same words in a non-weather sense.
NOT_WEATHER = re.compile(
    r"\b(cook\w*|oven|bak\w*|roast\w*|grill\w*|fever|body temperature|thermostat|fridge|freezer|water heater|"
    r"cpu|gpu|movie|song|book|snow white|rain man|brain ?storm\w*)\b",
    re.I,
)
TIME_WORDS = {
    "today", "tomorrow", "tonight", "now", "right", "the", "this", "morning", "afternoon", "evening",
    "week", "weekend", "later", "outside", "like", "currently", "please",
}
PLACE = re.compile(r"\b(?:in|for|at|near|around)\s+([A-Za-z][A-Za-z .,'-]*)$", re.I)


def _location(text: str) -> str | None:
    """The place after the last in/for/at, with time words trimmed from its end."""
    t = re.sub(r"[?!.]+$", "", text.strip())
    m = None
    for m in PLACE.finditer(t):
        pass
    if not m:
        return None
    words = m.group(1).replace(",", " , ").split()
    while words and (words[-1].lower() in TIME_WORDS or words[-1] == ","):
        words.pop()
    while words and words[0].lower() in {"the"}:
        words.pop(0)
    if not words or all(w.lower() in TIME_WORDS for w in words if w != ","):
        return None
    return " ".join(words).replace(" , ", ", ")


def match_weather(text: str) -> dict | None:
    if not text or NOT_WEATHER.search(text):
        return None
    if not (STRONG.search(text) or (FEEL.search(text) and FEEL_CONTEXT.search(text))):
        return None
    day = 1 if re.search(r"\btomorrow\b", text, re.I) else 0
    return {"location": _location(text), "day": day}
