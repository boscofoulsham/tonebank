import json
import urllib.error

import pytest

from tonebank import polish
from tonebank.errors import UserError


def reply(text):
    return {"content": [{"type": "text", "text": text}]}


def test_requires_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(UserError, match="ANTHROPIC_API_KEY"):
        polish.make_polisher("m", print)


def test_sends_only_rules_and_applies_reply(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-test")
    seen = {}

    def post(payload, key):
        seen["payload"], seen["key"] = payload, key
        return reply('["Be brief.", "No emoji."]')

    p = polish.make_polisher("model-x", print, post)
    assert p("skill", ["Make it shorter.", "No emojis."]) == ["Be brief.", "No emoji."]
    assert seen["key"] == "sk-test" and seen["payload"]["model"] == "model-x"
    assert json.loads(seen["payload"]["messages"][0]["content"]) == ["Make it shorter.", "No emojis."]
    assert set(seen["payload"]) == {"model", "max_tokens", "system", "messages"}


@pytest.mark.parametrize(
    "bad",
    [
        reply("not json"),
        reply('["only one"]'),
        reply("[1, 2]"),
        reply('{"a": 1}'),
        {"nope": 1},
        reply('["", "x"]'),
        reply(json.dumps(["x" * 500, "y"])),
    ],
)
def test_bad_replies_keep_original(monkeypatch, bad):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")
    warnings = []
    p = polish.make_polisher("m", warnings.append, lambda payload, key: bad)
    assert p("s", ["a b", "c d"]) == ["a b", "c d"]
    assert warnings and "keeping your wording" in warnings[0]


def test_network_error_keeps_original(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "k")
    warnings = []

    def boom(payload, key):
        raise urllib.error.URLError("offline")

    p = polish.make_polisher("m", warnings.append, boom)
    assert p("s", ["a b"]) == ["a b"]
    assert "offline" in warnings[0]


def test_code_fenced_json_is_accepted():
    assert polish.parse_reply(reply('```json\n["a b"]\n```'), 1) == ["a b"]


def test_post_builds_the_documented_request(monkeypatch):
    captured = {}

    class Resp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return b'{"content": []}'

    def fake_urlopen(req, timeout):
        captured["req"], captured["timeout"] = req, timeout
        return Resp()

    monkeypatch.setattr(polish.urllib.request, "urlopen", fake_urlopen)
    assert polish._post({"model": "m"}, "sk-1") == {"content": []}
    req = captured["req"]
    assert req.full_url == "https://api.anthropic.com/v1/messages" and req.get_method() == "POST"
    assert req.get_header("X-api-key") == "sk-1" and req.get_header("Anthropic-version") == "2023-06-01"
