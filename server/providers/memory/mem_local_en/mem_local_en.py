"""English long-term memory for the home speaker (a thin variant of xiaozhi's mem_local_short).

Same storage (data/.memory.yaml, one memory per device role) and the same save-at-end-of-session flow, but an
English prompt and English JSON, so Chinese text never reaches the model's context. Linked into
xiaozhi-server/core/providers/memory/mem_local_en by scripts/install-server.sh.
"""
import json
import time

from config.logger import setup_logging
from core.providers.memory.mem_local_short.mem_local_short import (
    MemoryProvider as ShortMemoryProvider,
    extract_json_data,
)

TAG = __name__
logger = setup_logging()

MEMORY_PROMPT = """You maintain the long-term memory of a voice assistant on a speaker in the home of Alan and Sarah
(two adults, no kids). You get the latest conversation and the current memory. Return the updated memory.

Rules:
- Keep only durable, useful facts: names, preferences, routines, plans and dates, people and pets they mention,
  things they asked you to remember. Skip small talk, weather, and the assistant's own guesses.
- Put a fact under "Alan" or "Sarah" only when the conversation makes clear who it is about (for example they say
  their name). Otherwise put it under "household". Never invent facts.
- If the user asks to forget something, remove it.
- Merge with the current memory: update changed facts, drop the stale ones, keep the most recent date.
- English only. Keep the whole JSON under 1200 characters.
- Output only the JSON, nothing else:
{"Alan": {"facts": [], "preferences": []}, "Sarah": {"facts": [], "preferences": []},
 "household": {"facts": []}, "plans": [{"date": "", "what": ""}], "follow_up": []}
"""


class MemoryProvider(ShortMemoryProvider):
    async def save_memory(self, msgs, session_id=None):
        if self.llm is None:
            logger.bind(tag=TAG).error("LLM is not set for memory provider")
            return None
        if len(msgs) < 2:
            return None
        lines = []
        for msg in msgs:
            content = msg.content
            try:
                if content and content.strip().startswith("{") and content.strip().endswith("}"):
                    data = json.loads(content)
                    content = data.get("content", content)
            except (ValueError, TypeError, AttributeError):
                pass
            if msg.role == "user":
                lines.append(f"User: {content}")
            elif msg.role == "assistant":
                lines.append(f"Assistant: {content}")
        text = "Latest conversation:\n" + "\n".join(lines)
        text += "\n\nCurrent memory:\n" + (self.short_memory or "(empty)")
        text += "\n\nCurrent time: " + time.strftime("%Y-%m-%d %H:%M")
        try:
            result = self.llm.response_no_stream(MEMORY_PROMPT, text, max_tokens=1200, temperature=0.2)
            json_str = extract_json_data(result)
            json.loads(json_str)
            self.short_memory = json_str
            self.save_memory_to_file()
            logger.bind(tag=TAG).info(f"memory saved ({len(json_str)} chars)")
        except Exception as e:  # noqa: BLE001 - a failed summary must not break the session close
            logger.bind(tag=TAG).error(f"memory save failed: {type(e).__name__}")
        return self.short_memory
