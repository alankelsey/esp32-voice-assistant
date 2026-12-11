"""Intent provider: weather questions go straight to the get_weather tool, everything else to the LLM.

No model decides about weather, so a small chat model can't skip the tool or invent numbers.
Linked into xiaozhi-server/core/providers/intent/keyword by scripts/install-server.sh.
"""
import json
from pathlib import Path
from typing import Dict, List

from config.logger import setup_logging

from ..base import IntentProviderBase
from .matcher import match_weather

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
        try:
            content = json.loads(text).get("content", text) if text.strip().startswith("{") else text
        except (ValueError, AttributeError):
            content = text
        if content.strip() == WAKE_GREETING and _announcement_pending():
            return json.dumps({"function_call": {"name": "announce", "arguments": {}}})
        hit = match_weather(content)
        if hit is None:
            return CONTINUE
        args = {"when": hit["when"]}
        if hit["location"]:
            args["location"] = hit["location"]
        logger.bind(tag=TAG).info(f"weather intent: {args}")
        return json.dumps({"function_call": {"name": "get_weather", "arguments": args}})
