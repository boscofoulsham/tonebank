"""Regression tests for independent review round 7 (REVIEW-7: pre-ticking, one-offs, unscoped, values, scopes).

Each test fails on the round-6 code (7f1942b). The policy, in one place: a rule is pre-ticked (high confidence) only
when two or more chats state the same thing, or when it comes from a standing list ("my rules:", "always ... from
now on"). A rule said once, however exact, is listed under "Review these", unticked.
"""

from pathlib import Path

import pytest

from tonebank import detect, rulekinds
from tonebank.classify import keyword_hits
from tonebank.config import Config, UserError, parse_config
from tonebank.harvest import harvest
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


def found(fix, draft=DRAFT):
    """The rules the detector reads from one correcting turn."""
    corrections, _ = detect.analyse(chat(0, fix, draft=draft))
    return [r for tc in corrections for r in tc.rules]


def conf(fixes, cfg=None, first=None):
    """{rule text: (confidence, chats seen)} after harvesting one chat per fix."""
    convs = [chat(i, f, **({"first": first} if first else {})) for i, f in enumerate(fixes)]
    res = harvest(convs, cfg or Config(), None, None, 1)
    return {c.text: (c.confidence, c.seen) for c in res.candidates}


# ------------------------------------------------------------------ T1: the pre-tick policy


ONE_OFFS = [
    "Keep it under 50 words this time.",
    "For this one only, keep it under 50 words.",
    "Just here, keep it under 50 words.",
    "Keep it under 50 words, just here.",
    "You don't need to keep it under 50 words.",
    "No need to keep it under 50 words.",
]


@pytest.mark.parametrize("sentence", ONE_OFFS)
def test_a_one_off_or_negated_limit_is_never_a_rule(sentence):
    assert found(sentence + " Too formal.") == ["Avoid being too formal."]


# ------------------------------------------------------------------ T3 / T5: promotion


# ------------------------------------------------------------------ T1 / T4: values


def test_dictated_quote_words_become_quote_marks():
    assert found("Never use quote leverage end quote. Too formal.") == [
        "Never use 'leverage'.",
        "Avoid being too formal.",
    ]
    assert found("Sign off with open quote Cheers, the crew close quote please.") == [
        "Sign off with 'Cheers, the crew'."
    ]


@pytest.mark.parametrize("tail", ["always", "please", "thanks", "ok", "yeah"])
def test_trailing_filler_is_not_part_of_a_value(tail):
    assert found(f"Sign off with Cheers, the crew {tail}. Too formal.")[0] == "Sign off with 'Cheers, the crew'."
    assert rulekinds.strip_filler_tail(f"Hiya {tail}") == "Hiya"


def test_maximum_2_please_about_hashtags_is_a_hashtag_limit():
    assert found("Too many hashtags, maximum 2 please.") == ["Use at most 2 hashtags."]
    assert found("Hashtags: maximum 2 please.") == ["Use at most 2 hashtags."]


def test_a_typo_in_a_ban_is_matched_to_the_spelling_in_the_draft():
    assert found("Never use levrage. Too formal.")[0] == "Never use 'leverage'."
    assert found("Ban sinergy and delited. Too formal.")[:2] == ["Never use 'synergy'.", "Never use 'delighted'."]
    assert rulekinds.draft_spelling("zebra", DRAFT) == "zebra"  # nothing within edit distance 2: kept as typed
    assert rulekinds.draft_spelling("obssessed", "she is obsessed with it") == "obsessed"  # one edit
    assert rulekinds.draft_spelling("levrage", "we leverage it") == "leverage"  # two edits, a longer word
    assert rulekinds.draft_spelling("bxxin", "we begin now") == "bxxin"  # a five-letter word gets one edit only


def test_ban_both_of_those_words_is_dropped_not_kept_as_a_rule_about_nothing():
    assert found("Ban both of those words. Too formal.") == ["Avoid being too formal."]


# ------------------------------------------------------------------ L1: phrasings


@pytest.mark.parametrize(
    "sentence,rule",
    [
        ("Hashtags max two.", "Use at most 2 hashtags."),
        ("Hashtags two max.", "Use at most 2 hashtags."),
        ("employees -> teammates", "Instead of 'employees', write 'teammates'."),
        ("Say 'use' rather than 'leverage'.", "Instead of 'leverage', write 'use'."),
        ("Lose the exclamation marks.", "No exclamation marks."),
        ("No more emojis.", "No emojis."),
        ("No more exclamation marks.", "No exclamation marks."),
        ("Keep it to three sentences.", "Keep it to 3 sentences."),
        ("Keep it under twenty words.", "Keep it under 20 words."),
        ("Maximum two hashtags.", "Use at most 2 hashtags."),
    ],
)
def test_l1_phrasings_are_read(sentence, rule):
    assert [r.text for r in rulekinds.structured_rules(sentence, False, DRAFT)] == [rule]


def test_no_more_than_is_still_a_limit_not_a_ban():
    assert [r.text for r in rulekinds.structured_rules("No more than 3 emojis.")] == ["Use at most 3 emojis."]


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


def test_l4_a_long_sentence_is_not_paired_with_an_unrelated_short_one():
    before = "We will leverage the synergy across every team to deliver outsized results this quarter."
    after = "Churn 2.1%."
    assert detect.build_pair(before, after, "Never use 'leverage'.") is None


def test_l4_a_phrase_that_is_a_whole_sentence_still_pairs_with_its_replacement():
    p = detect.build_pair(
        "I hope this finds you well. The flour is late.",
        "Hello. The flour is late.",
        "Never use 'I hope this finds you well'.",
    )
    assert p is not None and p.before == "I hope this finds you well." and p.after == "Hello."


@pytest.mark.parametrize("sentence", ["No comma this is too casual.", "This is all a bit stiff, honestly."])
def test_l5_these_remarks_are_not_unticked_junk_candidates(sentence):
    got = found(sentence)
    assert not any(r.lower().startswith(("no comma", "this is all")) for r in got), got


# ------------------------------------------------------------------ the README says what the code does


def test_readme_does_not_keep_the_claims_the_policy_removed():
    low = README.lower()
    assert "exact shape" not in low or "no longer" in low
    assert "marked unsure" not in low
    assert "still marked high confidence" not in low
    assert "tick every rule seen in 2+" not in low
