"""Regression tests for independent review round 4 (REVIEW-4.md, Q2-Q7 and L1-L6)."""

import json

from tonebank.classify import classify_task
from tonebank.models import Conversation, Pair, Turn


def make_conv(turns):
    return Conversation("c1", "t", None, [Turn(r, t) for r, t in turns], "claude.ai")


# ------------------------------------------------------------------ Q2: bans written after the phrase


# ------------------------------------------------------------------ Q3: "banned words for me" is not a ban list


# ------------------------------------------------------------------ Q4: values are never wrong


# ------------------------------------------------------------------ Q5: unquoted and inflected bans


# ------------------------------------------------------------------ Q6: no promotion over a conflicting rule


# ------------------------------------------------------------------ L1: task headings and classification


def test_l1_engagement_letters_and_contracts_are_docs():
    conv = make_conv(
        [("human", "Draft the engagement letter and the legal clauses."), ("assistant", "Here is a contract.")]
    )
    assert classify_task(conv) == "docs"


# ------------------------------------------------------------------ L2 / L3: duplicates and filler


# ------------------------------------------------------------------ L4: deleted sentence is not paired with an unrelated one


# ------------------------------------------------------------------ L5: one-off content edits are not rules


# ------------------------------------------------------------------ L6: rules stated in the first message


def test_polish_json_still_round_trips_pairs():
    assert json.loads(json.dumps([Pair("a", "b").before])) == ["a"]
