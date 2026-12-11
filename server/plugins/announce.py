"""announce: speak a one-time message (e.g. after a restart) the next time someone wakes the speaker.

Put the text in ~/.config/esp32-voice/announce.txt. The keyword intent sends the wake greeting here while that file
exists; the plugin speaks it once and deletes it. Needs enable_greeting: true in server/config.yaml.
"""
from pathlib import Path

from config.logger import setup_logging
from plugins_func.register import register_function, ToolType, ActionResponse, Action

TAG = __name__
logger = setup_logging()

ANNOUNCE_FILE = Path.home() / ".config" / "esp32-voice" / "announce.txt"

ANNOUNCE_FUNCTION_DESC = {
    "type": "function",
    "function": {
        "name": "announce",
        "description": "Speak the pending one-time announcement, if any.",
        "parameters": {"type": "object", "properties": {}, "required": []},
    },
}


def pending() -> bool:
    return ANNOUNCE_FILE.is_file() and ANNOUNCE_FILE.read_text(encoding="utf-8").strip() != ""


@register_function("announce", ANNOUNCE_FUNCTION_DESC, ToolType.WAIT)
def announce():
    try:
        text = ANNOUNCE_FILE.read_text(encoding="utf-8").strip()
        ANNOUNCE_FILE.unlink()
    except OSError:
        text = ""
    logger.bind(tag=TAG).info(f"announcement spoken ({len(text)} chars)")
    return ActionResponse(Action.RESPONSE, text or "I'm here.", text or "I'm here.")
