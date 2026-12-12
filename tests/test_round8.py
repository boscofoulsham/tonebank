"""Regression tests for independent review round 8 (scopes, promotion safety, dictation, phrasings).

Each test fails on the round-7 code (1c35d06).
"""

import re
from pathlib import Path

from test_round7 import found

from tonebank import classify
from tonebank.config import Config, parse_config
from tonebank.models import Conversation, Turn
from tonebank.scopes import suggest_scopes

ROOT = Path(__file__).resolve().parents[1]
LONG = "Our hassle free service is top-notch, seamless. artisanal bread, hand-made, magical." + " word" * 100


def _convs(rows):
    return [
        Conversation(f"c{i}", t, None, [Turn("human", x), Turn("assistant", "Ok.")], "claude.ai")
        for i, (t, x) in enumerate(rows)
    ]


FILLER = [(f"Misc {i}", "Explain compound interest simply.") for i in range(8)]


# -------------------------------------------------------------- scopes


def test_names_that_share_chats_become_one_scope_with_both_as_keywords():
    rows = []
    for i in range(4):  # a product and its company named in different messages of the same chats
        rows.append(
            Conversation(
                f"c{i}",
                f"Launch plan {i}",
                None,
                [
                    Turn("human", "Draft the Tallyfox release note."),
                    Turn("assistant", "Ok."),
                    Turn("human", "Now a hiring post for the Bramble Labs team."),
                    Turn("assistant", "Ok."),
                ],
                "claude.ai",
            )
        )
    got = suggest_scopes(rows + _convs(FILLER), Config())
    assert len(got) == 1 and set(got[0].keywords) == {"Bramble Labs", "Tallyfox"}


def test_two_names_that_never_share_a_chat_stay_two_scopes():
    rows = (
        [(f"Tallyfox note {i}", "Write a note for Tallyfox users.") for i in range(3)]
        + [(f"Bramble Labs post {i}", "Write a post for the Bramble Labs team.") for i in range(3)]
        + FILLER
    )
    assert len(suggest_scopes(_convs(rows), Config())) == 2


def test_accented_names_are_one_scope_with_an_unaccented_alias():
    rows = (
        [(f"Železný Pottery order {i}", "Write to the Železný Pottery customers.") for i in range(3)]
        + [(f"Zelezny Pottery reply {i}", "Reply to a Zelezny Pottery customer.") for i in range(2)]
        + FILLER
    )
    got = suggest_scopes(_convs(rows), Config())
    assert len(got) == 1 and "Zelezny" in got[0].keywords and "Železný" in got[0].keywords
    cfg = parse_config({"scopes": {"zelezny": {"keywords": ["Železný"]}}})
    conv = _convs([("Order", "Write to a Zelezny Pottery customer.")])[0]
    assert classify.assign_scope(conv, cfg) == "zelezny"


def test_an_invented_name_typed_in_lower_case_still_matches_and_is_not_proper_noun():
    rows = (
        [(f"Fernwick post {i}", "Write a post for Fernwick Studio.") for i in range(3)]
        + [("fernwick caption", "write a caption for fernwick studio")]
        + FILLER
    )
    got = suggest_scopes(_convs(rows), Config())
    assert len(got) == 1 and got[0].proper_noun is False
    cfg = parse_config({"scopes": {"fernwick": {"keywords": ["Fernwick Studio"]}}})
    assert classify.assign_scope(_convs(rows)[3], cfg) == "fernwick"


def test_a_rule_fragment_is_never_suggested_as_a_business():
    rows = [(f"Edit {i}", "Use British spelling please. Write a note for the shop.") for i in range(5)] + FILLER
    assert [s.name for s in suggest_scopes(_convs(rows), Config())] == []


# -------------------------------------------------------------- promotion


# -------------------------------------------------------------- dictation


def test_dictated_punctuation_is_undone_inside_values():
    got = found("never say hassle free period sign off with talk soon comma the Corvo crew period", LONG)
    assert "Never use 'hassle free'." in got
    assert "Sign off with 'Talk soon, the Corvo crew'." in got


def test_the_phrase_and_the_word_extract_the_whole_value():
    assert "Never use 'top notch'." in found("do not use the phrase top notch", LONG) or (
        "Never use 'top-notch'." in found("do not use the phrase top notch", LONG)
    )
    assert "Never use 'magical'." in found("please dont use the word magical", LONG)


# -------------------------------------------------------------- phrasings


def test_l1_phrasings():
    assert "Open with 'Hey there'." in found("open w/ Hey there.", LONG)
    assert "Open with 'Dear friends'." in found("start always Dear friends.", LONG)
    assert "Use at most 4 hashtags." in found("not more than four hashtags please", LONG)
    assert "Never use 'artisanal'." in found("artisanal is not good word, dont use.", LONG)
    assert "Sign off with 'Warmly, Studio'." in found("signoff shoud be Warmly, Studio", LONG)
    assert "Use British spelling." in found("english spelling please, not american", LONG)


def test_a_bare_dont_use_is_not_a_rule():
    assert not any(r.lower().startswith("dont use") for r in found("artisanal is not good word, dont use.", LONG))


def test_l2_a_reason_after_the_comma_is_not_part_of_the_phrase():
    got = found("dont say magical, every photographer on earth says magical", LONG)
    assert got == ["Never use 'magical'."]


# -------------------------------------------------------------- examples and docs


def test_assistant_preambles_are_not_part_of_the_example_text():
    from tonebank.parsers import _clean_turns

    turns = [
        Turn("human", "Write a note."),
        Turn("assistant", "Let me check the folder."),
        Turn("assistant", "Dear all, we are open."),
    ]
    out = _clean_turns(turns, True)
    assert [t.text for t in out if t.role == "assistant"] == ["Dear all, we are open."]


def test_the_changelog_has_no_round_numbers_in_its_released_line():
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert not re.search(r"\bround \d", text, re.I)
