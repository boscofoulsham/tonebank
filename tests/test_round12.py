"""Regression tests for independent review round 12 (recency, ban against request, closing lines, scope keywords).

Each test fails on the round-11 code (46acce2).
"""

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest

from tonebank import classify, textfold
from tonebank.config import Config
from tonebank.models import Conversation, Turn
from tonebank.scopes import suggest_scopes

try:  # absent on the code before review 12: the tests that use them then fail one by one, not at collection
    from tonebank.cli import _resolved_items
except ImportError:  # pragma: no cover
    _resolved_items = None
try:
    from tonebank.detect import fix_typos
except ImportError:  # pragma: no cover
    fix_typos = None

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
DRAFT = "Dear customer, we regret the delay to the delivery of your order."


def _chat(i, day, fix, title="Note", draft=DRAFT, final="Here is a rewrite."):
    turns = [Turn("human", "Write a note."), Turn("assistant", draft), Turn("human", fix), Turn("assistant", final)]
    return Conversation(f"c{i}", title, datetime.fromisoformat(f"{day}T10:00:00"), turns, "claude.ai")


def _ticked(items):
    return sorted(i.text for i in items if i.checked)


# ------------------------------------------------------------------ H2: examples never carry a closing line


# ------------------------------------------------------------------ H1: scope keywords


def _name_chats(k_full, k_bare, others=8, name="Quillfeather", noun="Signs"):
    chats = []
    for i in range(k_full):
        chats.append(
            _chat(
                i,
                f"2026-01-{i + 1:02d}",
                "Less formal please.",
                f"{name} {noun} flyer",
                draft=f"{name} {noun} makes signs.",
                first=None,
            )
            if False
            else Conversation(
                f"f{i}",
                f"{name} {noun} flyer",
                None,
                [
                    Turn("human", f"Write a flyer for {name} {noun}."),
                    Turn("assistant", "Dear all."),
                    Turn("human", "Less formal please."),
                    Turn("assistant", "Hi all."),
                ],
                "claude.ai",
            )
        )
    for i in range(k_bare):
        chats.append(
            Conversation(
                f"b{i}",
                f"{name.lower()} reply {i}",
                None,
                [
                    Turn("human", f"reply for {name.lower()}, my sign shop"),
                    Turn("assistant", "Dear all."),
                    Turn("human", "Less formal please."),
                    Turn("assistant", "Hi all."),
                ],
                "claude.ai",
            )
        )
    topics = ["tomatoes", "pensions", "kayaks", "tides", "violins", "mortgages", "ferrets", "kilns"]
    for i in range(others):
        chats.append(
            Conversation(
                f"o{i}",
                f"About {topics[i % 8]}",
                None,
                [
                    Turn("human", f"Tell me about {topics[i % 8]}."),
                    Turn("assistant", "Sure."),
                    Turn("human", "thanks"),
                    Turn("assistant", "Welcome."),
                ],
                "claude.ai",
            )
        )
    return chats


def test_a_name_followed_by_a_descriptor_is_shortened_even_when_the_bare_name_is_used_in_three_chats():
    found = suggest_scopes(_name_chats(4, 3), Config())
    assert [s.keywords for s in found] == [["Quillfeather"]]
    assert found[0].conversations >= 7


def test_the_shortening_still_applies_with_one_bare_chat():
    assert [s.keywords for s in suggest_scopes(_name_chats(4, 1), Config())] == [["Quillfeather"]]


@pytest.mark.parametrize(
    "keyword, text",
    [
        ("Đorđević", "email for Djordjevic Joinery"),
        ("Đorđević", "email for dordevic joinery"),
        ("Đorđević", "email for ĐORĐEVIĆ joinery"),
        ("Müller", "reply to Mueller and Sons"),
        ("Müller", "reply to Muller and Sons"),
        ("Gjørup", "note for Gjoerup Ironworks"),
        ("Gjørup", "note for Gjorup Ironworks"),
        ("Čapek", "note for Chapek Tours"),
        ("Ääni", "note for Aeaeni Labs"),
    ],
)
def test_common_alternative_transliterations_match_the_keyword(keyword, text):
    assert classify.keyword_hits(keyword, text, "") >= 1


def test_spellings_lists_the_plain_form_first_and_each_alternative_once():
    assert textfold.spellings("Đorđević") == ["Dordevic", "Djordjevic"]
    assert textfold.spellings("Plain") == ["Plain"]
    assert textfold.spellings("Müller") == ["Muller", "Mueller"]


def test_weekday_and_month_names_are_not_offered_as_businesses():
    chats = []
    for i in range(8):
        chats.append(
            Conversation(
                f"s{i}",
                f"Saturdays post {i}",
                None,
                [
                    Turn("human", f"Post for Saturdays, number {i}."),
                    Turn("assistant", "Ok."),
                    Turn("human", "thanks"),
                    Turn("assistant", "Welcome."),
                ],
                "claude.ai",
            )
        )
    assert suggest_scopes(chats, Config()) == []


def test_one_business_in_most_chats_is_reported_as_one_business_and_no_scopes_are_advised(tmp_path):
    chats = []
    for i in range(8):
        chats.append(
            {
                "uuid": f"u{i}",
                "name": f"Saltcrest Bakery note {i}" if i < 3 else f"Saltcrest note {i}",
                "created_at": f"2026-03-{i + 1:02d}T10:00:00Z",
                "chat_messages": [
                    {
                        "uuid": f"a{i}",
                        "sender": "human",
                        "text": "Write a note for Saltcrest Bakery." if i < 3 else "Write a note for saltcrest.",
                        "created_at": "2026-03-01T10:00:00Z",
                    },
                    {"uuid": f"b{i}", "sender": "assistant", "text": DRAFT, "created_at": "2026-03-01T10:00:10Z"},
                    {
                        "uuid": f"c{i}",
                        "sender": "human",
                        "text": "Use British spelling.",
                        "created_at": "2026-03-01T10:00:20Z",
                    },
                    {"uuid": f"d{i}", "sender": "assistant", "text": "Done.", "created_at": "2026-03-01T10:00:30Z"},
                ],
            }
        )
    src = tmp_path / "e"
    src.mkdir()
    (src / "conversations.json").write_text(json.dumps(chats), encoding="utf-8")
    env = {"PYTHONPATH": str(ROOT / "src"), "PATH": "/usr/bin:/bin"}
    r = subprocess.run(
        [sys.executable, "-m", "tonebank", "harvest", str(src)], capture_output=True, text=True, cwd=tmp_path, env=env
    )
    assert r.returncode == 0, r.stderr
    # one business in most chats is listed like any other (the guide tells the agent to check it with the person)
    assert "Saltcrest" in r.stdout and "not needed" not in r.stdout and "tonebank scopes" in r.stdout
    r = subprocess.run(
        [sys.executable, "-m", "tonebank", "scopes", str(src)], capture_output=True, text=True, cwd=tmp_path, env=env
    )
    assert "Saltcrest" in r.stdout and "not needed" not in r.stdout


# ------------------------------------------------------------------ L: phrasings


def _rules(fix, draft="Our wholesome hotel is the gold standard, serene and tranquil."):
    from tonebank.detect import analyse

    turns = [
        Turn("human", "write"),
        Turn("assistant", draft),
        Turn("human", fix),
        Turn("assistant", "Ok, shorter rewrite."),
    ]
    found, _ = analyse(Conversation("x", "t", None, turns, "claude.ai"), 3)
    return [r for tc in found for r in tc.rules]
