"""Tests for the web_answer plugin (router faked; no network)."""
import sys
import types
from pathlib import Path

import pytest

for m in ["config", "config.logger", "plugins_func", "plugins_func.register"]:
    sys.modules.setdefault(m, types.ModuleType(m))
_log = types.SimpleNamespace(bind=lambda **k: types.SimpleNamespace(info=lambda *a: None, warning=lambda *a: None, error=lambda *a: None))
sys.modules["config.logger"].setup_logging = lambda: _log
_r = sys.modules["plugins_func.register"]
_r.register_function = lambda *a: (lambda f: f)
_r.ToolType = types.SimpleNamespace(WAIT=1)
_r.Action = types.SimpleNamespace(RESPONSE="RESPONSE")
_r.ActionResponse = lambda *a: a
sys.path.insert(0, str(Path(__file__).parent.parent / "server/plugins"))
import web_answer as w  # noqa: E402


@pytest.mark.parametrize("raw,spoken", [
    ("The Seattle Seahawks won Super Bowl LX in February 2026, defeating the New England Patriots 29-13 "
     "[seahawks.com](https://www.seahawks.com/news/x).",
     "The Seattle Seahawks won Super Bowl LX in February 2026, defeating the New England Patriots 29-13."),
    ("The **Costco in Nampa** closes at **8:30 PM** today ([localmint.com](https://localmint.com/a)).",
     "The Costco in Nampa closes at 8:30 PM today."),
    ("See https://example.com/page for more [1].", "See for more."),
    ("Plain answer.", "Plain answer."),
])
def test_clean_for_speech(raw, spoken):
    assert w.clean_for_speech(raw) == spoken


class R:
    def __init__(self, status=200, content="It closes at **9 PM** [site](https://s)."):
        self.status_code, self._c, self.headers = status, content, {"X-Router-Tier": "none; reason=search-unavailable"}

    def json(self):
        return {"choices": [{"message": {"content": self._c}}]}


def test_ask_router_sends_web_search_and_cleans():
    seen = {}

    def post(url, json, timeout):
        seen.update(url=url, body=json)
        return R()

    assert w.ask_router("What time does Costco close?", post=post) == "It closes at 9 PM."
    assert seen["url"] == "http://127.0.0.1:11440/v1/chat/completions"
    assert seen["body"]["web_search"] is True
    assert seen["body"]["messages"][-1] == {"role": "user", "content": "What time does Costco close?"}


def test_ask_router_unavailable():
    assert w.ask_router("q", post=lambda *a, **k: R(status=503)) == w.UNAVAILABLE
    assert w.ask_router("q", post=lambda *a, **k: R(content="")) == w.UNAVAILABLE
