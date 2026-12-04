"""Regression tests for independent review round 7 (REVIEW-7: pre-ticking, one-offs, unscoped, values, scopes).

Each test fails on the round-6 code (7f1942b). The policy, in one place: a rule is pre-ticked (high confidence) only
when two or more chats state the same thing, or when it comes from a standing list ("my rules:", "always ... from
now on"). A rule said once, however exact, is listed under "Review these", unticked.
"""

import re
import sys
import tempfile
from pathlib import Path

import pytest

from tonebank import build as B
from tonebank import candidates as cand
from tonebank import cluster, detect, rulekinds
from tonebank.classify import keyword_hits
from tonebank.config import Config, UserError, parse_config
from tonebank.harvest import harvest
from tonebank.models import Conversation, Occurrence, Pair, Turn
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


def test_a_rule_said_in_one_chat_is_not_pre_ticked_however_exact():
    got = conf(["Never use 'leverage'. Keep it under 50 words. Sign off with 'Cheers, Sam'. Use British spelling."])
    assert got["Never use 'leverage'."] == ("low", 1)
    assert got["Keep it under 50 words."][0] == "low"
    assert all(c == "low" for c, _ in got.values())


def test_the_same_rule_in_two_chats_is_pre_ticked():
    got = conf(["Never use 'leverage'. Too formal.", "Never use 'leverage'. Too long."])
    assert got["Never use 'leverage'."] == ("high", 2)


def test_agreement_is_judged_after_normalising_case_quotes_filler_and_spoken_punctuation():
    got = conf(
        [
            "Never use 'Leverage' please. Too formal.",
            'Don\'t say "leverage", thanks. Too long.',
            "Never say open quote leverage close quote always. Too salesy.",
        ]
    )
    assert got["Never use 'leverage'."][1] == 3 and got["Never use 'leverage'."][0] == "high"


def test_two_chats_that_disagree_on_the_value_do_not_support_each_other():
    got = conf(["Keep it under 50 words. Too long.", "Keep it under 80 words. Too long."])
    assert got["Keep it under 50 words."] == ("low", 1) and got["Keep it under 80 words."] == ("low", 1)


def test_a_my_rules_list_is_a_standing_list_and_is_pre_ticked_from_one_chat():
    first = (
        "My rules:\n- never use 'leverage'\n- keep it under 80 words\n- sign off with 'Cheers, Sam'\n\nWrite a note."
    )
    convs = [
        Conversation(
            "c0",
            "Rules chat",
            None,
            [Turn("human", first), Turn("assistant", DRAFT), Turn("human", "Thanks."), Turn("assistant", "Welcome.")],
            "claude.ai",
        )
    ]
    res = harvest(convs, Config(), None, None, 1)
    by = {c.text: c.confidence for c in res.candidates}
    assert by["Never use 'leverage'."] == "high" and by["Keep it under 80 words."] == "high"


def test_an_inline_rules_list_is_a_standing_list_too():
    first = "Here are my rules: no exclamation marks, american spelling and keep it under 200 words. Write a note."
    convs = [
        Conversation(
            "c0",
            "Rules chat",
            None,
            [Turn("human", first), Turn("assistant", DRAFT), Turn("human", "Thanks."), Turn("assistant", "Ok.")],
            "claude.ai",
        )
    ]
    by = {c.text: c.confidence for c in harvest(convs, Config(), None, None, 1).candidates}
    assert by["No exclamation marks."] == "high" and by["Keep it under 200 words."] == "high"


def test_always_from_now_on_is_a_standing_rule():
    got = conf(["Always sign off with 'Cheers, Sam' from now on. Too formal.", "Too long."])
    assert got["Sign off with 'Cheers, Sam'."][0] == "high"
    assert detect.is_standing("Always sign off with 'Cheers, Sam'.")  # a standing change since review 13
    assert detect.is_standing("From now on never use 'leverage'.")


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


@pytest.mark.parametrize("sentence", ONE_OFFS)
def test_a_one_off_never_counts_as_support_for_the_same_rule_said_once_for_good(sentence):
    got = conf(["Keep it under 50 words. Too long.", sentence + " Too formal."])
    assert got["Keep it under 50 words."] == ("low", 1)


def test_every_phrase_the_readme_says_suspends_a_rule_does_suspend_it():
    section = README.split("**One-off and negated limits.**", 1)[1].split("\n- ", 1)[0]
    listed = re.findall(r"`([^`]+)`", section)
    assert len(listed) >= 6
    for phrase in listed:
        assert rulekinds.suspends(phrase), phrase
    for phrase in ("this time", "for this one only", "just here", "you don't need to", "no need to"):
        assert phrase in listed, phrase


# ------------------------------------------------------------------ T3 / T5: promotion


def occ(text, conv, scope, standing=False):
    return Occurrence(text, conv, "t" + conv, "2026-01-01", scope, "email", 3, [], None, True, False, standing)


def test_an_unscoped_chat_never_counts_towards_everywhere():
    cs = cluster.cluster_all([occ("No emojis.", "a", "bakery"), occ("No emojis.", "b", "unscoped")], "everywhere")
    assert sorted(c.scope for c in cs) == ["bakery", "unscoped"]
    assert not any(c.promoted for c in cs) and all(c.seen == 1 for c in cs)


def test_a_promoted_rule_does_not_list_the_unscoped_chat_among_its_sources():
    cs = cluster.cluster_all(
        [
            occ("No em dashes.", "a", "bakery"),
            occ("No em dashes.", "b", "bikes"),
            occ("No em dashes.", "c", "unscoped"),
        ],
        "everywhere",
    )
    promoted = next(c for c in cs if c.scope == "everywhere")
    assert promoted.seen == 2 and promoted.promoted == ["bakery", "bikes"]
    assert not any("tc" in str(s) for s in promoted.sources)


def test_two_scopes_plus_unscoped_with_a_different_value_is_not_promoted():
    cs = cluster.cluster_all(
        [
            occ("No emojis.", "a", "bakery"),
            occ("No emojis.", "b", "bikes"),
            occ("Use at most 2 emojis.", "c", "unscoped"),
        ],
        "everywhere",
    )
    assert not any(c.scope == "everywhere" for c in cs)


def test_a_rule_is_not_promoted_when_a_third_scope_holds_a_spelling_variant_of_it():
    cs = cluster.cluster_all(
        [
            occ("Use British spelling.", "a", "bakery"),
            occ("Use British spelling.", "b", "bikes"),
            occ("Use American spelling.", "c", "cafe"),
        ],
        "everywhere",
    )
    assert not any(c.scope == "everywhere" for c in cs)


def test_the_everywhere_skill_carries_no_examples(tmp_path):
    ex = [Pair("Hi all, Crumb & Co here. Hello.", "Hello."), Pair("Dear sir, I hope all is well.", "Hi.")]
    it = cand.Item("everywhere", "email", "No emojis.", True, None, 2, 2, "", "bakery, bikes", ex)
    cfg = parse_config({"scopes": {"bakery": {"keywords": ["Crumb & Co"]}, "bikes": {"keywords": ["Spoke"]}}})
    B.build([it], cfg, tmp_path / "out", tmp_path / "out" / "skills", today="2026-12-03", split_by_task=True)
    text = (tmp_path / "out" / "skills" / "everywhere-email-style" / "SKILL.md").read_text(encoding="utf-8")
    assert "Instead of" not in text and "Crumb" not in text and "Dear sir" not in text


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


def test_l3_the_literal_quickstart_on_the_reviewer_export_makes_one_orrin_scope():
    sys.path.insert(0, str(ROOT / "tests" / "realistic"))
    import evalset

    with tempfile.TemporaryDirectory() as d:
        convs = evalset.make("rev7_make.py", Path(d) / "x", "home/.claude/projects")
    lit = evalset.literal_config(convs)["scopes"]
    orrin = [v for v in lit.values() if "Pocketroster" in v["keywords"]]
    assert len(orrin) == 1 and any(k.startswith("Orrin") for k in orrin[0]["keywords"])
    assert lit["kettle"].get("proper_noun") is True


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


def test_l6_stats_use_singular_and_plural_correctly(tmp_path):
    from tonebank.cli import main

    cwd = Path.cwd()
    import os

    os.chdir(tmp_path)
    try:
        d = tmp_path / "export"
        d.mkdir()
        import json

        conv = [
            {
                "uuid": "u1",
                "name": "One",
                "created_at": "2026-03-01T10:00:00Z",
                "updated_at": "2026-03-01T10:00:00Z",
                "chat_messages": [
                    {"uuid": "a", "sender": "human", "text": "Write a note.", "created_at": "2026-03-01T10:00:00Z"},
                    {
                        "uuid": "b",
                        "sender": "assistant",
                        "text": "Dear all, hello.",
                        "created_at": "2026-03-01T10:00:10Z",
                    },
                    {
                        "uuid": "c",
                        "sender": "human",
                        "text": "Too formal. Never use 'Dear'.",
                        "created_at": "2026-03-01T10:00:20Z",
                    },
                    {"uuid": "e", "sender": "assistant", "text": "Hi all.", "created_at": "2026-03-01T10:00:30Z"},
                ],
            }
        ]
        (d / "conversations.json").write_text(json.dumps(conv), encoding="utf-8")
        assert main(["harvest", str(d)]) == 0
        import io
        from contextlib import redirect_stdout

        buf = io.StringIO()
        with redirect_stdout(buf):
            main(["stats"])
    finally:
        os.chdir(cwd)
    out = buf.getvalue()
    assert "Harvested 1 conversation (" in out and "1 correcting turn." in out
    assert "conversations (" not in out and "turns." not in out


# ------------------------------------------------------------------ the README says what the code does


def test_readme_names_the_policy_and_its_cap():
    assert "**two or more chats**" in README and "**standing rule**" in README
    assert "Review these" in README and "67.3%" in README


def test_readme_does_not_keep_the_claims_the_policy_removed():
    low = README.lower()
    assert "exact shape" not in low or "no longer" in low
    assert "marked unsure" not in low
    assert "still marked high confidence" not in low
    assert "tick every rule seen in 2+" not in low


def test_the_everywhere_skill_example_claim_in_the_readme_is_true():
    assert "the `everywhere` skill carries no examples at all" in README


def test_nothing_is_high_confidence_with_a_single_chat_unless_stated_as_standing():
    convs = [chat(0, "Never use 'leverage'. Keep it under 50 words. Too formal. No emojis. Use British spelling.")]
    res = harvest(convs, Config(), None, None, 1)
    assert res.candidates and not [c for c in res.candidates if c.confidence == "high"]
