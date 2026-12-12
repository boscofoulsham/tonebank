"""Regression tests for independent review round 13 (openers against bans, one recency policy, scope simulation,
privacy of the repository).

Each test fails on the round-12 code (e770947).
"""

import hashlib
import re
import subprocess
from pathlib import Path

import pytest
from test_round12 import DRAFT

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


# ------------------------------------------------------------------ H2, M2, M3: one policy for newer rules


def test_a_rule_given_for_one_reason_only_is_not_a_rule():
    for fix in ("Keep it under 50 words, this one's for the newsletter.", "Use British spelling for this client."):
        assert _rules(DRAFT, fix) == []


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


# ------------------------------------------------------------------ fixture place names

_DISALLOWED_WORD_HASHES = {
    "b9612660d6b879f8513b86964b6ad94294151b12c7361ff637897cb26c206231",
    "1cd0c6e75ea988b96b2fc05cda5b7b93152664c773f5a39a6c29f0abddba59e4",
}


def _tracked_files():
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split("\n")
    return [ROOT / p for p in out if p and (ROOT / p).is_file() and not p.endswith((".png", ".gz"))]


def test_fixture_place_names_allowlist():
    seen = []
    for f in _tracked_files():
        for w in set(re.findall(r"[a-z]+", f.read_text(encoding="utf-8", errors="ignore").lower())):
            if hashlib.sha256(w.encode()).hexdigest() in _DISALLOWED_WORD_HASHES:
                seen.append((f.name, hashlib.sha256(w.encode()).hexdigest()[:8]))
    assert not seen


def test_fixture_street_names_allowlist():
    street = re.compile(r"\b(?:ul|ulica|ulice|rue|via|strasse|straße)\.?\s+[A-ZŁŚŻ][a-zł]+")
    hits = [
        f.name
        for f in _tracked_files()
        if f.suffix in (".py", ".json", ".md") and street.search(f.read_text(encoding="utf-8", errors="ignore"))
    ]
    assert not hits
