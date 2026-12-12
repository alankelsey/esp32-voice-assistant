"""Intent provider: weather questions go straight to the get_weather tool, everything else to the LLM.

No model decides about weather, so a small chat model can't skip the tool or invent numbers.
Linked into xiaozhi-server/core/providers/intent/keyword by scripts/install-server.sh.
"""
import asyncio
import json
from pathlib import Path
from typing import Dict, List

from config.logger import setup_logging

from ..base import IntentProviderBase
from .matcher import match_search, match_weather

TAG = __name__
logger = setup_logging()

CONTINUE = '{"function_call": {"name": "continue_chat"}}'
# What the server feeds in when someone says only the wake word (enable_greeting: true).
WAKE_GREETING = "嘿，你好呀"
ANNOUNCE_FILE = Path.home() / ".config" / "esp32-voice" / "announce.txt"


def _announcement_pending() -> bool:
    try:
        return ANNOUNCE_FILE.read_text(encoding="utf-8").strip() != ""
    except OSError:
        return False


class IntentProvider(IntentProviderBase):
    async def detect_intent(self, conn, dialogue_history: List[Dict], text: str) -> str:
        # A tool call right after connecting can beat the async tool-handler setup (seen with the text client);
        # wait up to 2 s so it doesn't fail with the server's built-in (Chinese) timeout message.
        for _ in range(20):
            if getattr(conn, "func_handler", None) is not None:
                break
            await asyncio.sleep(0.1)
        try:
            content = json.loads(text).get("content", text) if text.strip().startswith("{") else text
        except (ValueError, AttributeError):
            content = text
        if content.strip() == WAKE_GREETING and _announcement_pending():
            return json.dumps({"function_call": {"name": "announce", "arguments": {}}})
        hit = match_weather(content)
        if hit is None:
            if match_search(content):
                logger.bind(tag=TAG).info("search intent")
                return json.dumps({"function_call": {"name": "web_answer", "arguments": {"query": content}}})
            return CONTINUE
        args = {"when": hit["when"]}
        if hit["location"]:
            args["location"] = hit["location"]
        logger.bind(tag=TAG).info(f"weather intent: {args}")
        return json.dumps({"function_call": {"name": "get_weather", "arguments": args}})
