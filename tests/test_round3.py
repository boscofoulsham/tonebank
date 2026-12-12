"""Regression tests for independent review round 3 (REVIEW-3.md, R1-R8)."""

import json
import os
from pathlib import Path

from tonebank import candidates as cand
from tonebank import polish
from tonebank.classify import classify_task
from tonebank.models import Conversation, Turn

ROOT = Path(__file__).resolve().parents[1]
ENV = {"PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8", "PATH": os.environ.get("PATH", "")}


def item(scope, task, text, seen=2, checked=True, promoted="", examples=()):
    return cand.Item(scope, task, text, checked, None, seen, seen, "", promoted, list(examples))


# ------------------------------------------------------------------ R2: direct rules and mixed turns


# ------------------------------------------------------------------ R1: ban lists as data


# ------------------------------------------------------------------ R5: near duplicates


# ------------------------------------------------------------------ R6: polish and redaction


def test_r6_polish_skips_rules_redaction_would_change_and_warns():
    warned = []
    sent = []

    def post(payload, key):
        sent.append(json.loads(payload["messages"][0]["content"]))
        return {"content": [{"type": "text", "text": json.dumps(["Be brief."])}]}

    os.environ["ANTHROPIC_API_KEY"] = "k"
    try:
        p = polish.make_polisher("m", warned.append, post, names=["Sam"])
        out = p("s", ["Sign off as Sam.", "Make it shorter."])
    finally:
        del os.environ["ANTHROPIC_API_KEY"]
    assert sent == [["Make it shorter."]] and out[0] == "Sign off as Sam." and warned


# ------------------------------------------------------------------ R7: email-shaped chats


def test_r7_chat_with_no_email_word_but_an_email_shaped_draft_is_email():
    conv = Conversation(
        "1",
        "Dana quote",
        None,
        [
            Turn("human", "Answer Dana about the quote."),
            Turn("assistant", "Hi Dana,\n\nThanks for the quote. Tuesday works for us.\n\nCheers,\nSam"),
        ],
        "claude.ai",
    )
    assert classify_task(conv) == "email"


# ------------------------------------------------------------------ R8: CLI messages


def test_r8_summary_pluralises_transcripts():
    from tonebank.cli import _summary
    from tonebank.harvest import HarvestResult

    for n, word in ((1, "1 transcript)"), (3, "3 transcripts)")):
        res = HarvestResult(conversations=n, by_source={"transcript": n})
        assert word in _summary(res, [])
