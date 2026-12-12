"""Pure keyword matcher for weather questions (no xiaozhi imports, so it can be unit-tested).

match_weather(text) -> {"location": str | None, "when": WHEN} for a weather question, else None, where WHEN is
"now", "tonight", "tomorrow", "weekend", "week" or a weekday name ("monday" ... "sunday").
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
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
FEEL_CONTEXT = re.compile(
    r"\b(outside|out there|today|tomorrow|tonight|this (?:morning|afternoon|evening)|weekend|this week|"
    r"monday|tuesday|wednesday|thursday|friday|saturday|sunday)\b|\bis it\b|\bwill it\b",
    re.I,
)
# Same words in a non-weather sense.
NOT_WEATHER = re.compile(
    r"\b(cook\w*|oven|bak\w*|roast\w*|grill\w*|fever|body temperature|thermostat|fridge|freezer|water heater|"
    r"cpu|gpu|movie|song|book|snow white|rain man|brain ?storm\w*)\b",
    re.I,
)
TIME_WORDS = {
    "today", "tomorrow", "tonight", "now", "right", "the", "this", "morning", "afternoon", "evening",
    "week", "weekend", "later", "outside", "like", "currently", "please", "on", "next", "few", "days",
    "coming", "over", *WEEKDAYS, *(d + "'s" for d in WEEKDAYS),
}
PREP = re.compile(r"\b(?:in|for|at|near|around)\s+", re.I)
TRIM = TIME_WORDS | {"in", "for", "at", "near", "around"}


def _location(text: str) -> str | None:
    """The place after an in/for/at, trying the last one first, with time words trimmed from its end."""
    t = re.sub(r"[?!.]+$", "", text.strip())
    for m in reversed(list(PREP.finditer(t))):
        rest = t[m.end():]
        if not re.fullmatch(r"[A-Za-z][A-Za-z .,'-]*", rest):
            continue
        words = rest.replace(",", " , ").split()
        while words and (words[-1].lower() in TRIM or words[-1] == ","):
            words.pop()
        while words and words[0].lower() == "the":
            words.pop(0)
        if words and not all(w.lower() in TRIM for w in words if w != ","):
            return " ".join(words).replace(" , ", ", ")
    return None


def match_weather(text: str) -> dict | None:
    if not text or NOT_WEATHER.search(text):
        return None
    if not (STRONG.search(text) or (FEEL.search(text) and FEEL_CONTEXT.search(text))):
        return None
    return {"location": _location(text), "when": _when(text)}


def _when(text: str) -> str:
    """Which forecast the question is about."""
    t = text.lower()
    if re.search(r"\bweekend\b", t):
        return "weekend"
    if re.search(r"\b(this week|next week|next (?:few|couple of|\d+) days|coming days|week ahead|rest of the week)\b", t):
        return "week"
    for day in WEEKDAYS:
        if re.search(rf"\b{day}\b", t):
            return day
    if re.search(r"\btomorrow\b", t):
        return "tomorrow"
    if re.search(r"\btonight\b", t):
        return "tonight"
    return "now"


# --- web search -------------------------------------------------------------------------------------------
# Explicit search phrasing, or questions that need today's facts. General knowledge ("why is the sky blue")
# stays with the chat model. Weather is matched first, by match_weather.
SEARCH = [
    re.compile(r"\b(search (?:the web |online |the internet )?for|look up|google|find out)\b", re.I),
    re.compile(r"\b(latest|news|headlines?|breaking)\b", re.I),
    re.compile(r"\bwho (?:won|is winning|is leading|leads|is ahead)\b", re.I),
    re.compile(r"\b(?:what(?:'s| is| was) the score|final score|score of)\b", re.I),
    re.compile(r"\b(?:what time|when) (?:does|do|is|are|will) .+\b(?:open|close|closing|opening|start|kick ?off)\b", re.I),
    re.compile(r"\b(?:is|are) .+ open (?:now|today|tonight|tomorrow|on \w+)\b|\bopening hours\b|\bstore hours\b", re.I),
    re.compile(r"\b(?:how much (?:is|are|does|do) .+ (?:cost|go for)|price of|stock price|how much is (?:a |an |the )?\w+ (?:right now|today))\b", re.I),
    re.compile(r"\b(?:what(?:'s| is) (?:happening|going on)|what happened)\b.*\b(?:today|tonight|this week|yesterday|right now|in the news|in \w+)\b", re.I),
    re.compile(r"\b(?:when is|when's) the next\b", re.I),
]
NOT_SEARCH = re.compile(r"\b(remember|forget|remind me|set a timer|timer|alarm)\b", re.I)


def match_search(text: str) -> bool:
    """True when the question should be answered from a web search."""
    if not text or NOT_SEARCH.search(text) or match_weather(text) is not None:
        return False
    return any(p.search(text) for p in SEARCH)
