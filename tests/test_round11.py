"""Regression tests for independent review round 11 (accepted drafts, whole-skill conflicts, unplaced rules, phrasings).

Each test fails on the round-10 code (6c7a61c).
"""

import sys
from pathlib import Path

from test_round1 import cli

from tonebank import candidates as cand
from tonebank import classify
from tonebank.config import Config, parse_config
from tonebank.models import Conversation, Turn

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).parent))

# ------------------------------------------------------------------ H1: the whole of every accepted draft is read

LONG = (
    "Hello friends, the shop is open every day this week and we have plenty of stock on the shelves. "
    "Our curated selection changes with the seasons, and the staff are always glad to help you choose. "
    "Come in, have a look round, and tell us what you think of the new range before the weekend."
)


def _chat(i, title, fix, draft="Dear sir, we hope this finds you well.", final="Done.", first="Write a note."):
    turns = [Turn("human", first), Turn("assistant", draft), Turn("human", fix), Turn("assistant", final)]
    return Conversation(f"c{i}", title, None, turns, "claude.ai")


CFG = parse_config(
    {"scopes": {"a": {"keywords": ["Acme"]}, "b": {"keywords": ["Bolt"]}, "c": {"keywords": ["Cobalt"]}}}
)


def _ban_chats():
    return [
        _chat(1, "Acme note", "Never use 'curated'. Too formal."),
        _chat(2, "Acme reply", "Never use 'curated'. Too long."),
        _chat(3, "Bolt note", "Never use 'curated'. Too formal."),
        _chat(4, "Bolt reply", "Never use 'curated'. Too long."),
    ]


# ------------------------------------------------------------------ H2: a skill never holds both sides of a conflict

NO_SCOPES = Config()


def _ticked(*rows):
    return [
        cand.Item("everywhere", task, text, True, None, n, n, f'"Chat {text[:6]}" (2026-03-01)')
        for task, text, n in rows
    ]


# ------------------------------------------------------------------ M1: a ticked rule is never silently ignored


def test_build_uses_a_rule_written_under_the_scope_heading(tmp_path):
    out = tmp_path / "tonebank"
    out.mkdir()
    (out / "candidates.md").write_text(
        "## Scope: everywhere\n\n- [x] Never use 'synergy'.\n\n### Task: email\n\n- [x] Be warm.\n", encoding="utf-8"
    )
    r = cli("build", "--no-zip", cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    assert "synergy" in (out / "skills" / "everywhere-style" / "SKILL.md").read_text(encoding="utf-8")
    again = cli("build", "--no-zip", cwd=tmp_path)
    assert "No changes: skills already match the ticked rules." in again.stdout


def test_a_ticked_rule_outside_every_scope_is_listed_and_build_exits_non_zero(tmp_path):
    out = tmp_path / "tonebank"
    out.mkdir()
    (out / "candidates.md").write_text(
        "- [x] Never use 'synergy'.\n\n## Scope: everywhere\n\n### Task: email\n\n- [x] Be warm.\n", encoding="utf-8"
    )
    r = cli("build", "--no-zip", cwd=tmp_path)
    assert r.returncode == 1
    assert "Never use 'synergy'." in r.stderr and "not applied" in r.stderr
    again = cli("build", "--no-zip", cwd=tmp_path)
    assert again.returncode == 1 and "No changes: skills already match" not in again.stdout
    assert "Never use 'synergy'." in again.stderr


# ------------------------------------------------------------------ L1-L6


def _rules(fix, draft="Hello, we hope this finds you well, leverage the synergy."):
    from test_round7 import found

    return found(fix, draft)


def test_l5_a_class_chat_is_not_a_code_chat():
    yoga = Conversation(
        "y",
        "Morning class promo post",
        None,
        [
            Turn("human", "Write a social post about the morning class."),
            Turn("assistant", "Join us for the morning class at seven."),
            Turn("human", 'Always use the word "ritual" when you describe the morning class.'),
        ],
        "claude.ai",
    )
    assert classify.classify_task(yoga) != "code"
    code = Conversation(
        "c",
        "Python class",
        None,
        [Turn("human", "class Account(Base):\n    pass\nWhy does this class fail?"), Turn("assistant", "Because.")],
        "claude.ai",
    )
    assert classify.classify_task(code) == "code"


def test_l6_the_round6_reviewers_phrase_is_gone():
    phrase = "roll" + " well"
    paths = [*(ROOT / "src").rglob("*.py"), ROOT / "README.md", *(ROOT / "tests").rglob("*")]
    hits = [
        str(p)
        for p in paths
        if p.is_file()
        and p.suffix in (".py", ".md", ".json")
        and p.name != "test_round11.py"
        and phrase in p.read_text(encoding="utf-8", errors="replace").lower()
    ]
    assert hits == []
    guard = (ROOT / "tests" / "test_examples_readme.py").read_text(encoding="utf-8")
    assert '"roll" + " well"' in guard
