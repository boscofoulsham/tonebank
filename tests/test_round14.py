"""Regression tests for independent review round 14 (taken-back rules, limits never promoted, one draft check in
harvest and build, whole-word clashes, one-off reasons, freelancer clients, invented test data).

Each test fails on the round-13 code (887342c).
"""

import re
import subprocess
import sys
from pathlib import Path

import pytest
from test_round12 import _chat
from test_round13 import _rules

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).parent / "realistic"))

try:  # absent on the code before review 14
    from tonebank.rulekinds import is_lift
except ImportError:  # pragma: no cover
    is_lift = None


# ------------------------------------------------------------------ H1: a rule taken back is a change, not support


def _ban_chats(extra):
    return [
        _chat(1, "2026-03-10", "Never use 'heirloom'."),
        _chat(2, "2026-04-10", "Never use 'heirloom'."),
        *extra,
    ]


# ------------------------------------------------------------------ H2: limits are never promoted


# ------------------------------------------------------------------ H3: the test data is described as it is


def test_the_readme_and_changelog_do_not_claim_every_town_is_invented():
    for name in ("README.md", "CHANGELOG.md"):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert "Every street, town" not in text and "every street, town" not in text


def test_fixture_phone_numbers_and_addresses_are_in_reserved_ranges():
    bad = []
    for f in subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split():
        p = ROOT / f
        if not p.is_file() or p.suffix not in (".py", ".json", ".md", ".txt", ".toml"):
            continue
        text = p.read_text(encoding="utf-8", errors="ignore")
        for m in re.finditer(r"(?<![\d.])(?!0{6})(?:0\d{3,4}[ ]?\d{3}[ ]?\d{3,4}|07\d{3}[ ]?\d{6})(?![\d.])", text):
            n = m.group(0).replace(" ", "")
            if not (n.startswith("01632960") or n.startswith("07700900")):
                bad.append((f, m.group(0)))
        for m in re.finditer(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)", text):
            if m.group(1).lower() not in ("example.com", "example.org", "users.noreply.github.com", "anthropic.com"):
                bad.append((f, m.group(0)))
        if "example.co.uk" in text and not f.startswith("tests/test_round14"):
            bad.append((f, "example.co.uk"))
    assert not bad, bad[:5]


# ------------------------------------------------------------------ H4: harvest and build use one draft check


# ------------------------------------------------------------------ M1: a clash is between whole words


# ------------------------------------------------------------------ M3: a one-off reason is not support


@pytest.mark.parametrize(
    "fix",
    [
        "Use 'we' on this one, it's from the association.",
        "For this piece use we.",
        "No hashtags on this one, it's for the parish newsletter.",
    ],
)
def test_a_correction_for_one_piece_states_no_rule(fix):
    assert _rules("I am pleased to share the news. #news", fix) == []


# ------------------------------------------------------------------ L1, L5


def test_a_comma_list_of_bans_ending_in_a_hyphenated_phrase_keeps_every_item():
    got = _rules(
        "Our streamlined tool will empower you to grab the low-hanging fruit.",
        "Don't use streamlined, empower, low-hanging fruit.",
    )
    assert got == ["Never use 'streamlined'.", "Never use 'empower'.", "Never use 'low-hanging fruit'."]


def test_the_hint_for_several_names_mentions_the_freelancer_case():
    text = (ROOT / "src" / "tonebank" / "cli.py").read_text(encoding="utf-8")
    assert "freelancer and your rules are the same" in text
