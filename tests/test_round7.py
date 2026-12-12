"""Regression tests for independent review round 7 (REVIEW-7: pre-ticking, one-offs, unscoped, values, scopes).

Each test fails on the round-6 code (7f1942b). The policy, in one place: a rule is pre-ticked (high confidence) only
when two or more chats state the same thing, or when it comes from a standing list ("my rules:", "always ... from
now on"). A rule said once, however exact, is listed under "Review these", unticked.
"""

from pathlib import Path

import pytest

from tonebank.classify import keyword_hits
from tonebank.config import Config, UserError, parse_config
from tonebank.models import Conversation, Turn
from tonebank.scopes import suggest_scopes

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")

DRAFT = (
    "Dear guest, we hope to leverage synergy and a bespoke approach! #travel #bath #spa 🙂 "
    "Hi all, the delighted team at Ottersby Yarn Co says hello. Best, Ottersby"
)


def chat(i, fix, first="Write a note about the spring sale.", draft=DRAFT, title=None):
    return Conversation(
        f"c{i}",
        title or f"Chat {i}",
        None,
        [Turn("human", first), Turn("assistant", draft), Turn("human", fix), Turn("assistant", "Done.")],
        "claude.ai",
    )


# ------------------------------------------------------------------ T1: the pre-tick policy


ONE_OFFS = [
    "Keep it under 50 words this time.",
    "For this one only, keep it under 50 words.",
    "Just here, keep it under 50 words.",
    "Keep it under 50 words, just here.",
    "You don't need to keep it under 50 words.",
    "No need to keep it under 50 words.",
]


# ------------------------------------------------------------------ T1 / T4: values


# ------------------------------------------------------------------ L1: phrasings


# ------------------------------------------------------------------ L2 / L3: scopes


def test_l2_a_business_named_like_a_common_word_matches_only_as_a_proper_noun():
    kettle = "Write a post for Kettle about the new menu."
    assert keyword_hits("Kettle", kettle, "Menu post", True) == 1
    assert keyword_hits("Kettle", "I need a new kettle for the office.", "Office", True) == 0
    assert keyword_hits("Kettle", "kettle descaling tips", "Tips", True) == 0
    assert keyword_hits("Kettle", "kettle descaling tips", "Kettle tips", True) > 0  # a title names it
    assert keyword_hits("Kettle", "I need a new kettle.", "Office", False) == 1  # the old, plain matching


def test_l2_scopes_write_flags_a_common_word_business_and_config_reads_it():
    convs = [
        Conversation(
            f"c{i}",
            f"Kettle crew post {i}",
            None,
            [Turn("human", "Write a post for the Kettle crew about our new kettle."), Turn("assistant", "Ok.")],
            "claude.ai",
        )
        for i in range(3)
    ] + [
        Conversation(
            f"d{i}",
            f"Misc {i}",
            None,
            [Turn("human", "Explain compound interest simply."), Turn("assistant", "Ok.")],
            "claude.ai",
        )
        for i in range(8)
    ]
    sug = suggest_scopes(convs, Config())
    kettle = next(s for s in sug if s.name == "kettle")
    assert kettle.proper_noun is True
    cfg = parse_config({"scopes": {"kettle": {"keywords": ["Kettle"], "proper_noun": True}}})
    assert cfg.proper_scopes == {"kettle"}
    with pytest.raises(UserError, match="proper_noun must be true or false"):
        parse_config({"scopes": {"kettle": {"keywords": ["Kettle"], "proper_noun": "yes"}}})


def _named(texts):
    return [
        Conversation(f"c{i}", t, None, [Turn("human", x), Turn("assistant", "Ok.")], "claude.ai")
        for i, (t, x) in enumerate(texts)
    ]


def test_l3_a_product_named_beside_its_company_is_one_scope_with_aliases():
    texts = (
        [(f"Pocketroster by Orrin Labs launch {i}", "Write a note for Pocketroster by Orrin Labs.") for i in range(2)]
        + [(f"Orrin Labs hiring post {i}", "Write a hiring post for Orrin Labs.") for i in range(3)]
        + [(f"Pocketroster release notes {i}", "Release notes for Pocketroster: swaps and exports.") for i in range(4)]
        + [(f"Misc {i}", "Explain compound interest simply.") for i in range(8)]
    )
    got = suggest_scopes(_named(texts), Config())
    assert len(got) == 1 and got[0].name == "orrin" and got[0].keywords == ["Orrin", "Pocketroster"]


# ------------------------------------------------------------------ L4 / L5 / L6


# ------------------------------------------------------------------ the README says what the code does


def test_readme_does_not_keep_the_claims_the_policy_removed():
    low = README.lower()
    assert "exact shape" not in low or "no longer" in low
    assert "marked unsure" not in low
    assert "still marked high confidence" not in low
    assert "tick every rule seen in 2+" not in low
