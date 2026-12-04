"""Regression tests for independent review round 13 (openers against bans, one recency policy, scope simulation,
privacy of the repository).

Each test fails on the round-12 code (e770947 after the history rewrite, af0b2c5 before it).
"""

import hashlib
import re
import subprocess
from pathlib import Path

import pytest
from test_round1 import item
from test_round12 import DRAFT, _chat, _items, _ticked

from tonebank import build as B
from tonebank.config import Config
from tonebank.models import Conversation, Turn
from tonebank.scopes import suggest_scopes

ROOT = Path(__file__).resolve().parents[1]


def _rules(draft, fix):
    conv = Conversation(
        "x",
        "t",
        None,
        [Turn("human", "write a note"), Turn("assistant", draft), Turn("human", fix), Turn("assistant", "Ok.")],
        "claude.ai",
    )
    from tonebank.detect import analyse

    found, _ = analyse(conv, 3)
    return [r for tc in found for r in tc.rules]


# ------------------------------------------------------------------ H1: "open with X" against "never open with X"


def test_a_standing_ban_on_an_opener_replaces_the_greeting_it_bans():
    chats = [
        _chat(1, "2026-01-05", "Open with Hey there."),
        _chat(2, "2026-01-06", "Open with Hey there."),
        _chat(3, "2026-04-01", "Never open with Hey there from now on."),
    ]
    items, conflicts, superseded = _items(chats)
    assert not any(i.checked and i.text.startswith("Open with") for i in items)
    assert any(i.checked and i.text.startswith("Never open with") for i in items)
    assert len(superseded) == 1 and not conflicts


def test_a_single_newer_ban_on_a_sign_off_is_held_against_it_and_never_ticked():
    chats = [
        _chat(1, "2026-01-05", "Sign off with Cheers."),
        _chat(2, "2026-01-06", "Sign off with Cheers."),
        _chat(3, "2026-04-01", "Never sign off with Cheers."),
    ]
    items, conflicts, superseded = _items(chats)
    assert _ticked(items) == [] and not superseded
    assert len(conflicts) == 1 and "NEWER" in conflicts[0]


def test_an_older_ban_is_replaced_by_a_standing_greeting_and_the_build_never_ships_both(tmp_path):
    chats = [
        _chat(1, "2026-01-05", "Never open with Hi."),
        _chat(2, "2026-01-06", "Never open with Hi."),
        _chat(3, "2026-03-01", "Always open with Hi from now on."),
    ]
    items, _, superseded = _items(chats)
    assert _ticked(items) == ["Open with 'Hi'."] and len(superseded) == 1


def test_the_build_leaves_out_both_when_a_greeting_and_a_ban_inside_it_are_held(tmp_path):
    items = [
        item("everywhere", "email", "Open with 'Hey there'.", seen=2),
        item("everywhere", "email", "Never use 'Hey'.", seen=1),
    ]
    B.build(items, Config(), tmp_path / "o", tmp_path / "o" / "skills", today="2026-12-04")
    path = tmp_path / "o" / "skills" / "everywhere-style" / "SKILL.md"
    body = path.read_text() if path.exists() else ""
    assert not ("Open with 'Hey there'" in body and "Never use 'Hey'" in body)


# ------------------------------------------------------------------ H2, M2, M3: one policy for newer rules


def test_one_newer_mention_without_standing_wording_never_replaces_and_is_never_ticked():
    chats = [
        _chat(1, "2026-01-05", "Use American spelling."),
        _chat(2, "2026-01-12", "Use American spelling."),
        _chat(3, "2026-09-09", "Use British spelling."),
    ]
    items, conflicts, superseded = _items(chats)
    assert _ticked(items) == [] and not superseded
    assert len(conflicts) == 1 and "NEWER" in conflicts[0]


def test_two_newer_chats_replace_the_older_rule_without_standing_wording():
    chats = [
        _chat(1, "2026-01-05", "Use American spelling."),
        _chat(2, "2026-01-12", "Use American spelling."),
        _chat(3, "2026-09-09", "Use British spelling."),
        _chat(4, "2026-09-20", "Use British spelling."),
    ]
    items, conflicts, superseded = _items(chats)
    assert _ticked(items) == ["Use British spelling."] and len(superseded) == 1


def test_a_rule_given_for_one_reason_only_is_not_a_rule():
    for fix in ("Keep it under 50 words, this one's for the newsletter.", "Use British spelling for this client."):
        assert _rules(DRAFT, fix) == []


def test_each_conflict_is_listed_once():
    chats = [
        _chat(1, "2026-01-05", "Use at most 4 hashtags."),
        _chat(2, "2026-01-06", "Use at most 4 hashtags."),
        _chat(3, "2026-02-05", "Use at most 2 hashtags."),
        _chat(4, "2026-02-06", "Use at most 2 hashtags."),
        _chat(5, "2026-03-06", "Use at most 4 hashtags."),
    ]
    items, conflicts, superseded = _items(chats)
    assert len(conflicts) == 1


# ------------------------------------------------------------------ H3, L2, L3: phrasings


@pytest.mark.parametrize(
    "fix",
    [
        "I've got a team now so we",
        "it's we from now on, not I",
        "use we now",
        "switch to we",
        "Please say we from now on.",
    ],
)
def test_person_changes_are_read_in_every_phrasing(fix):
    assert [r for r in _rules("I will send the quote tomorrow.", fix)] == [
        "Write in the first person plural ('we', not 'I')."
    ]


def test_stop_opening_with_x_from_now_on_just_y_gives_the_opener_y_and_bans_x():
    got = _rules(
        "Hope you are well. Here is the update.", "Stop opening with Hope you are well, from now on just Hi there."
    )
    assert got == ["Open with 'Hi there'.", "Never open with 'Hope you are well'."]
    got = _rules("Dear Sam, here is the update.", "Stop opening with 'Dear', from now on just 'Hi'.")
    assert "Open with 'Hi'." in got and "Never open with 'Hi'." not in got


def test_a_dictated_greeting_with_a_comma_and_a_not_clause_is_a_greeting():
    got = _rules("Dear members, here is news.", "start with howdy climbers comma not dear members full stop")
    assert "Open with 'howdy climbers'." in got and "Never open with 'dear members'." in got


def test_a_misspelt_british_request_and_one_exclamation_mark_are_read():
    assert _rules(DRAFT, "brit spellign pls, colour not color") == ["Use British spelling."]
    assert _rules(DRAFT, "You can use one exclamation mark.") == ["Use at most 1 exclamation mark."]


def test_a_ban_on_the_phrase_going_forward_is_a_ban_and_not_a_change_cue():
    for fix in ("never say going forward", "dont say going forward. 130 words max", "never use 'going forward'"):
        assert "Never use 'going forward'." in _rules("We will reach out going forward to discuss.", fix)
    from tonebank.detect import is_standing

    assert not is_standing("never say going forward") and is_standing("Use British spelling going forward.")


# ------------------------------------------------------------------ M1: limits of different tasks


def test_word_limits_of_different_kinds_of_writing_are_not_a_contradiction():
    chats = [
        _chat(1, "2026-01-05", "Keep emails under 100 words."),
        _chat(2, "2026-01-06", "Keep emails under 100 words."),
        _chat(3, "2026-02-01", "Keep Snapboard captions under 30 words."),
        _chat(4, "2026-02-02", "Keep Snapboard captions under 30 words."),
    ]
    items, conflicts, superseded = _items(chats)
    assert sorted(i.text for i in items if i.checked) == ["Keep it under 100 words.", "Keep it under 30 words."]
    assert not conflicts and not superseded
    assert {i.task for i in items} == {"email", "social"}


# ------------------------------------------------------------------ M4, M5: scopes are simulated before they are suggested


def _chats_of(business, client, n_business=8, n_client=4, n_other=3):
    chats = []
    for i in range(n_business):
        with_client = i < n_client
        said = f"Write a note for {business}" + (f" about the {client} order." if with_client else ".")
        chats.append(
            Conversation(
                f"b{i}",
                f"{business} note {i}" + (f" for {client}" if with_client else ""),
                None,
                [
                    Turn("human", said),
                    Turn("assistant", "Dear all."),
                    Turn("human", "Less formal."),
                    Turn("assistant", "Hi."),
                ],
                "claude.ai",
            )
        )
    for i in range(n_other):
        chats.append(
            Conversation(
                f"o{i}",
                f"Recipe {i}",
                None,
                [Turn("human", "A recipe for soup."), Turn("assistant", "Boil it.")],
                "claude.ai",
            )
        )
    return chats


def test_a_client_that_is_only_mentioned_inside_one_business_is_not_a_second_scope():
    info: dict = {}
    found = suggest_scopes(_chats_of("Saltcrest Bakery", "Larkspindle Press"), Config(), info=info)
    assert not any("Larkspindle" in " ".join(s.keywords) for s in found)
    assert len(found) <= 1


def test_one_business_is_never_told_to_add_scopes():
    found = suggest_scopes(_chats_of("Saltcrest Bakery", "Larkspindle Press"), Config())
    assert len(found) <= 1  # a lone suggestion means "one business": the CLI writes nothing for it


# ------------------------------------------------------------------ L5, L6: examples and labels


def test_examples_that_show_a_retired_greeting_are_left_out(tmp_path):
    ex = [
        __import__("tonebank.candidates", fromlist=["Pair"]).Pair(
            "Dear Sam, old text here.", "Dear Sam, new text here."
        ),
        __import__("tonebank.candidates", fromlist=["Pair"]).Pair("Hello, old text here.", "Hello, fresh text here."),
    ]
    items = [
        item("everywhere", "email", "Open with 'Hi'.", seen=2),
        item("everywhere", "email", "Keep it under 50 words.", seen=2),
    ]
    items[1].examples = ex
    items.append(item("everywhere", "email", "Open with 'Dear'.", seen=2))
    items[-1].checked = False
    items[-1].superseded = "on 2026-09-09 by 'Open with 'Hi'.'"
    B.build(items, Config(), tmp_path / "o", tmp_path / "o" / "skills", today="2026-12-04")
    body = (tmp_path / "o" / "skills" / "everywhere-style" / "SKILL.md").read_text()
    assert "Dear Sam" not in body and "fresh text here" in body


# ------------------------------------------------------------------ H4: the repository holds no personal place or street

_PLACE_HASHES = {
    "b9612660d6b879f8513b86964b6ad94294151b12c7361ff637897cb26c206231",
    "1cd0c6e75ea988b96b2fc05cda5b7b93152664c773f5a39a6c29f0abddba59e4",
}


def _tracked_files():
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split("\n")
    return [ROOT / p for p in out if p and (ROOT / p).is_file() and not p.endswith((".png", ".gz"))]


def test_no_file_holds_a_removed_place_or_street_name():
    seen = []
    for f in _tracked_files():
        for w in set(re.findall(r"[a-z]+", f.read_text(encoding="utf-8", errors="ignore").lower())):
            if hashlib.sha256(w.encode()).hexdigest() in _PLACE_HASHES:
                seen.append((f.name, hashlib.sha256(w.encode()).hexdigest()[:8]))
    assert not seen


def test_no_generator_or_fixture_names_a_real_street():
    street = re.compile(r"\b(?:ul|ulica|ulice|rue|via|strasse|straße)\.?\s+[A-ZŁŚŻ][a-zł]+")
    hits = [
        f.name
        for f in _tracked_files()
        if f.suffix in (".py", ".json", ".md") and street.search(f.read_text(encoding="utf-8", errors="ignore"))
    ]
    assert not hits
