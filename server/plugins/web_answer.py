"""web_answer: answer a question from a live web search (through the local-llm-kit router), spoken directly.

The keyword intent sends search-style questions here ("who won…", "what time does … close", "latest news…").
The router sends them to OpenRouter with the web plugin and never to the CPU model, so nothing is guessed.
"""
import re
import time

import httpx

from config.logger import setup_logging
from plugins_func.register import register_function, ToolType, ActionResponse, Action

TAG = __name__
logger = setup_logging()

ROUTER_URL = "http://127.0.0.1:11440/v1/chat/completions"
UNAVAILABLE = "Sorry, I can't look that up right now."

WEB_ANSWER_FUNCTION_DESC = {
    "type": "function",
    "function": {
        "name": "web_answer",
        "description": "Answer a question that needs current information from the web.",
        "parameters": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "The user's question."}},
            "required": ["query"],
        },
    },
}


def clean_for_speech(text: str) -> str:
    """Drop markdown links, URLs, citations and formatting so TTS reads plain sentences."""
    t = re.sub(r"\(?\[[^\]]*\]\([^)]*\)\)?", "", text or "")       # [site](url), also wrapped in ( )
    t = re.sub(r"https?://\S+", "", t)                              # bare URLs
    t = re.sub(r"\[\d+\]", "", t)                                   # [1] style citations
    t = re.sub(r"[*_`#]+", "", t)                                   # bold / italics / code / headers
    t = re.sub(r"\(\s*\)", "", t)                                   # empty parentheses left behind
    t = re.sub(r"\s+([.,;:!?])", r"\1", t)                         # space before punctuation
    t = re.sub(r"\s{2,}", " ", t).strip()
    return t


def ask_router(query: str, post=httpx.post) -> str:
    system = (
        "You are Spark, a voice speaker in Nampa, Idaho. Today is " + time.strftime("%A, %B %d, %Y") + ". "
        "Answer in one or two short spoken sentences from the search results. Plain text only; never read out "
        "links, URLs or source names in brackets. If the results don't answer it, say you couldn't find it."
    )
    body = {"messages": [{"role": "system", "content": system}, {"role": "user", "content": query}], "web_search": True}
    r = post(ROUTER_URL, json=body, timeout=25)
    if r.status_code != 200:
        logger.bind(tag=TAG).warning(f"router refused web search: HTTP {r.status_code} {r.headers.get('X-Router-Tier', '')}")
        return UNAVAILABLE
    text = clean_for_speech(r.json()["choices"][0]["message"].get("content") or "")
    return text or UNAVAILABLE


@register_function("web_answer", WEB_ANSWER_FUNCTION_DESC, ToolType.WAIT)
def web_answer(query: str = ""):
    try:
        answer = ask_router(query) if query.strip() else UNAVAILABLE
    except Exception as e:  # noqa: BLE001 - a failed search must still produce a spoken reply
        logger.bind(tag=TAG).error(f"web search failed: {type(e).__name__}")
        answer = UNAVAILABLE
    logger.bind(tag=TAG).info(f"web answer spoken ({len(answer)} chars)")
    return ActionResponse(Action.RESPONSE, answer, answer)
