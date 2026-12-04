"""Regression tests for independent review round 3 (REVIEW-3.md, R1-R8)."""

import json
import os
import re
from pathlib import Path

import pytest

from tonebank import build as B
from tonebank import candidates as cand
from tonebank import cluster, polish, rulekinds
from tonebank.classify import classify_task
from tonebank.cli import main
from tonebank.config import Config, parse_config
from tonebank.detect import extract_turn_rules, score_turn
from tonebank.models import Conversation, Occurrence, Pair, Turn

ROOT = Path(__file__).resolve().parents[1]
ENV = {"PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8", "PATH": os.environ.get("PATH", "")}


def rules_of(turn):
    score, sents, _ = score_turn(turn)
    return extract_turn_rules(sents) if score >= 3 else []


def occ(text, conv, scope="s", task="email"):
    return Occurrence(text, conv, "t", "2026-01-01", scope, task, 3, [], None)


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


def test_r1_each_phrase_is_counted_on_its_own_and_ranks():
    occs = [
        occ(f"Never use '{w}'.", f"c{i}") for i, w in enumerate(["delve", "leverage", "delve", "delve", "leverage"])
    ]
    clusters = cluster.cluster_all(occs, "general", 0.5, 2, True)
    seen = {c.text: c.seen for c in clusters}
    assert seen["Never use 'delve'."] == 3 and seen["Never use 'leverage'."] == 2


def test_r1_ban_lists_become_one_rule_most_repeated_first(tmp_path):
    items = [
        item("shop", "email", "Never use 'leverage'.", seen=2),
        item("shop", "email", "Never use 'delve'.", seen=5),
        item("shop", "social", "Never use 'seamless'.", seen=3),
    ]
    text = skill_text(tmp_path, items)["shop-style"]
    assert "Never use these words or phrases: 'delve', 'seamless', 'leverage'." in text
    assert text.count("Never use these words") == 1


def test_r1_aliases_and_quoting_do_not_split_one_ban():
    a = rulekinds.identity("Never use 'I hope this email finds you well'.")
    b = rulekinds.identity("Stop opening with I hope you're well.")
    assert a == b and a.startswith("ban:")
    assert rulekinds.identity("Never use 'delve'.") == rulekinds.identity("Don't use the word 'delve'.")


# ------------------------------------------------------------------ parameterised rules never merge values


def test_different_limits_never_merge_and_neither_is_kept(tmp_path):
    items = [
        item("shop", "email", "Keep it under 120 words.", seen=4),
        item("shop", "email", "Keep it under 80 words.", seen=2),
        item("shop", "email", "Make it shorter."),
    ]
    text = skill_text(tmp_path, items)["shop-style"]
    assert "120 words" not in text and "80 words" not in text and "Make it shorter." in text
    assert rulekinds.identity("Keep it under 120 words.") != rulekinds.identity("Keep it under 80 words.")


# ------------------------------------------------------------------ R3: sign-offs stay in their own scope


def test_r3_signoffs_are_never_promoted_and_never_appear_in_everywhere():
    occs = [occ("Sign off with 'Cheers, Sam'.", "c1", "bakery"), occ("Sign off with 'Cheers, Sam'.", "c2", "bike")]
    clusters = cluster.cluster_all(occs, "general", 0.5, 2, True)
    assert sorted(c.scope for c in clusters) == ["bakery", "bike"]


def test_r3_everywhere_skill_has_no_signoff_or_signoff_example(tmp_path):
    ex = [Pair("Hi Sam, thanks.\n\nCheers, Sam", "Hi Sam, thanks.")]
    items = [
        item("general", "email", "Make it shorter.", promoted="a, b", examples=ex),
        item("a", "email", "Sign off with 'Cheers, Sam'.", examples=ex),
        item("b", "email", "Sign off with 'Thanks, Ali'."),
    ]
    cfg = parse_config({"scopes": {"a": {"keywords": ["x"]}, "b": {"keywords": ["y"]}}})
    skills = skill_text(tmp_path, items, cfg)
    assert "Cheers" not in skills["general-style"] and "Sign off" not in skills["general-style"]
    assert "Sign off with 'Cheers, Sam'." in skills["a-style"] and "Thanks, Ali" not in skills["a-style"]


# ------------------------------------------------------------------ design 4: skills per scope


def test_one_skill_per_scope_with_sections_and_split_by_task_keeps_the_old_layout(tmp_path):
    items = [item("shop", "email", "Make it shorter."), item("shop", "social", "No hashtags.")]
    one = skill_text(tmp_path / "a", items)
    assert sorted(one) == ["shop-style"]
    assert "## Email rules" in one["shop-style"] and "## Social post rules" in one["shop-style"]
    many = skill_text(tmp_path / "b", items, split_by_task=True)
    assert sorted(many) == ["shop-email-style", "shop-social-style"]


def test_description_says_when_to_use_the_skill(tmp_path):
    text = skill_text(tmp_path, [item("shop", "email", "Make it shorter."), item("shop", "social", "No hashtags.")])[
        "shop-style"
    ]
    desc = re.search(r'^description: "(.*)"$', text, re.M).group(1)
    assert desc.startswith("Style rules for shop") and "Use when" in desc and len(desc) <= 200


# ------------------------------------------------------------------ R5: near duplicates


def test_r5_quoted_and_unquoted_signoffs_are_one_rule():
    assert rulekinds.identity("Sign off with 'Cheers, Sam'.") == rulekinds.identity("Sign off with Cheers, Sam.")


def test_r5_chatgpt_is_not_a_person_name_signature():
    a = cluster.canon_tokens("Avoid sounding like Chattergen.")
    b = cluster.canon_tokens("Avoid sounding like Twinbot.")
    assert not any(t.startswith("c:") and "chattergen" in t for t in a | b)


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


def test_q7_listed_names_are_redacted_in_signoffs_and_bans_too():
    from tonebank.harvest import redact_rule

    assert redact_rule("Sign off with 'Cheers, Sam'.", ["Sam"]) == "Sign off with 'Cheers, [name]'."
    assert redact_rule("Never use 'Sam'.", ["Sam"]) == "Never use '[name]'."
    assert redact_rule("Always cc Sam Jones.", ["Sam"]) == "Always cc [name] Jones."
    assert redact_rule("Sign off with 'Cheers, Sam'.", []) == "Sign off with 'Cheers, Sam'."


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


def test_r8_out_pointing_at_a_file_is_a_clear_error(tmp_path, capsys):
    f = tmp_path / "afile"
    f.write_text("x")
    assert main(["harvest", str(ROOT / "examples" / "claude-export.zip"), "--out", str(f)]) == 2
    err = capsys.readouterr().err
    assert "is a file, not a folder" in err and "Errno" not in err


def test_r8_empty_source_does_not_blame_a_filter_nobody_gave(tmp_path, capsys):
    p = tmp_path / "conversations.json"
    p.write_text("[]")
    assert main(["harvest", str(p), "--out", str(tmp_path / "w")]) == 2
    err = capsys.readouterr().err
    assert "after filtering" not in err and "no conversations" in err


def test_r8_summary_pluralises_transcripts():
    from tonebank.cli import _summary
    from tonebank.harvest import HarvestResult

    for n, word in ((1, "1 transcript)"), (3, "3 transcripts)")):
        res = HarvestResult(conversations=n, by_source={"transcript": n})
        assert word in _summary(res, [])
