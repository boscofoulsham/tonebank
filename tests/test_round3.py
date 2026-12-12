"""Regression tests for independent review round 3 (REVIEW-3.md, R1-R8)."""

import json
import os
from pathlib import Path

import pytest

from tonebank import build as B
from tonebank import candidates as cand
from tonebank import polish, rulekinds
from tonebank.classify import classify_task
from tonebank.config import Config
from tonebank.detect import extract_turn_rules, score_turn
from tonebank.models import Conversation, Turn

ROOT = Path(__file__).resolve().parents[1]
ENV = {"PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8", "PATH": os.environ.get("PATH", "")}


def rules_of(turn):
    score, sents, _ = score_turn(turn)
    return extract_turn_rules(sents) if score >= 3 else []


def item(scope, task, text, seen=2, checked=True, promoted="", examples=()):
    return cand.Item(scope, task, text, checked, None, seen, seen, "", promoted, list(examples))


def skill_text(tmp_path, items, cfg=None, **kw):
    out = tmp_path / "out"
    B.build(items, cfg or Config(), out, out / "skills", today="2026-12-03", **kw)
    return {p.parent.name: p.read_text(encoding="utf-8") for p in (out / "skills").glob("*/SKILL.md")}


# ------------------------------------------------------------------ R2: direct rules and mixed turns


@pytest.mark.parametrize(
    "turn,expected",
    [
        ("Use British spelling please.", ["Use British spelling."]),
        ("UK English pls", ["Use British spelling."]),
        ("Two hashtags max.", ["Use at most 2 hashtags."]),
        ("Keep it to three sentences.", ["Keep it to 3 sentences."]),
        ("Write it in the first person.", ["Write in the first person."]),
        ("No 'leverage', no 'seamless'.", ["Never use 'leverage'.", "Never use 'seamless'."]),
        ("Not keen on the exclamation marks.", ["No exclamation marks."]),
        ("Hmm no. Shorter, and warmer.", ["Make it shorter.", "Make it warmer."]),
        (
            "Keep it to three sentences. British spelling (optimise). No exclamation marks. Sign off 'Thanks, Sam'.",
            [
                "Keep it to 3 sentences.",
                "Use British spelling.",
                "No exclamation marks.",
                "Sign off with 'Thanks, Sam'.",
            ],
        ),
        (
            "Ugh. Every rule I've given you: no exclamation marks, never 'leverage' or 'seamless'.",
            ["No exclamation marks.", "Never use 'leverage'.", "Never use 'seamless'."],
        ),
        (
            "Please don't use the word 'delve'. Or 'seamless'. It sounds like AI.",
            ["Never use 'delve'.", "Never use 'seamless'.", "Avoid sounding like AI."],
        ),
    ],
)
def test_r2_direct_style_rules_are_detected_and_none_is_lost(turn, expected):
    assert rules_of(turn) == expected


@pytest.mark.parametrize(
    "turn",
    [
        "Perfect, no changes.",
        "No, it's fine as it is. Thanks.",
        "Write a new email to the supplier",
        "Great, thanks. Don't worry about adding a time window.",
    ],
)
def test_r2_ordinary_turns_are_not_rules(turn):
    assert rules_of(turn) == []


@pytest.mark.parametrize(
    "turn,expected",
    [
        ("Too corporate. Sound like a person.", ["Avoid being too corporate.", "Sound like a person."]),
        ("It sounds like a robot.", ["Avoid sounding like a robot."]),
        ("Sounds like AI, make it warmer.", ["Avoid sounding like AI.", "Make it warmer."]),
    ],
)
def test_sound_like_keeps_its_polarity(turn, expected):
    assert rules_of(turn) == expected


def test_r4_filler_and_one_off_wording_are_dropped():
    out = rules_of("Ugh, sounds like a robot. Shorter pls.")
    assert out == ["Avoid sounding like a robot.", "Make it shorter."]
    assert rules_of("Too long, cut it in half. And never use 'delve'.")[-1] == "Never use 'delve'."
    assert not any("Every rule" in r for r in rules_of("Every rule I've given you: no emojis, no exclamation marks."))


# ------------------------------------------------------------------ R1: ban lists as data


def test_r1_aliases_and_quoting_do_not_split_one_ban():
    a = rulekinds.identity("Never use 'I hope this email finds you well'.")
    b = rulekinds.identity("Stop opening with I hope you're well.")
    assert a == b and a.startswith("ban:")
    assert rulekinds.identity("Never use 'delve'.") == rulekinds.identity("Don't use the word 'delve'.")


# ------------------------------------------------------------------ parameterised rules never merge values


# ------------------------------------------------------------------ R3: sign-offs stay in their own scope


# ------------------------------------------------------------------ design 4: skills per scope


# ------------------------------------------------------------------ R5: near duplicates


def test_r5_quoted_and_unquoted_signoffs_are_one_rule():
    assert rulekinds.identity("Sign off with 'Cheers, Sam'.") == rulekinds.identity("Sign off with Cheers, Sam.")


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
