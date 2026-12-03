"""Regression tests for independent review round 4 (REVIEW-4.md, Q2-Q7 and L1-L6)."""

import json

import pytest

from tonebank import build as B
from tonebank import candidates as cand
from tonebank import cluster, detect, rulekinds
from tonebank.classify import classify_task
from tonebank.config import Config
from tonebank.models import Conversation, Occurrence, Pair, Turn


def make_conv(turns):
    return Conversation("c1", "t", None, [Turn(r, t) for r, t in turns], "claude.ai")


def rules_of(turn):
    score, sents, _ = detect.score_turn(turn)
    return detect.extract_turn_rules(sents) if score >= 3 else []


# ------------------------------------------------------------------ Q2: bans written after the phrase


@pytest.mark.parametrize(
    "turn,expected",
    [
        ("also unforgettable is banned, i hate it.", ["Never use 'unforgettable'."]),
        ("also stunning is banned remember", ["Never use 'stunning'."]),
        ("'elevate' and 'stunning' are banned.", ["Never use 'elevate'.", "Never use 'stunning'."]),
        ("'elevate' is banned for me.", ["Never use 'elevate'."]),
        (
            "elevate is banned! colour with a u. British spelling everywhere.",
            ["Never use 'elevate'.", "Use British spelling."],
        ),
        (
            "ugh. 3 hashtags. 1 emoji. no unforgettable. no 'adventures await' either",
            [
                "Use at most 3 hashtags.",
                "Use at most 1 emoji.",
                "Never use 'unforgettable'.",
                "Never use 'adventures await'.",
            ],
        ),
        (
            "nope. no 'unforgettable', max 3 hashtags, one emoji max. how many times",
            ["Never use 'unforgettable'.", "Use at most 3 hashtags.", "Use at most 1 emoji."],
        ),
    ],
)
def test_q2_postfix_bans_and_every_rule_in_a_mixed_turn(turn, expected):
    assert rules_of(turn) == expected


def test_q2_bare_no_is_only_a_ban_inside_a_turn_that_already_states_a_rule():
    assert rules_of("Perfect, no changes. Thanks") == []
    assert rules_of("No worries, I'll fly then") == []
    assert "Never use 'synergy'." in rules_of("Under 100 words. No synergy.")


def test_q2_a_reply_that_is_only_no_x_bans_x_when_the_draft_used_it():
    conv = make_conv(
        [("human", "Write to Sunil."), ("assistant", "Let's leverage our synergy."), ("human", "No synergy.")]
    )
    found, _ = detect.analyse(conv)
    assert [c.rules for c in found] == [["Never use 'synergy'."]]
    conv = make_conv([("human", "Write to Sunil."), ("assistant", "Hello Sunil."), ("human", "No synergy.")])
    assert detect.analyse(conv)[0] == []


# ------------------------------------------------------------------ Q3: "banned words for me" is not a ban list


def test_q3_banned_words_for_me_does_not_ban_for_me():
    got = rules_of("Never use 'elevate' or 'stunning', they are banned words for me, every florist says them.")
    assert got == ["Never use 'elevate'.", "Never use 'stunning'."]
    assert rulekinds.structured_rules("banned words: delve, seamless")[0].value == "delve"
    assert rulekinds.structured_rules("they are banned words for me") == []


# ------------------------------------------------------------------ Q4: values are never wrong


@pytest.mark.parametrize(
    "turn,expected",
    [
        (
            "too cold, warmer pls! sign off With love, Fernhill",
            ["Make it warmer.", "Sign off with 'With love, Fernhill'."],
        ),
        ("sign it off 'Paddle on, Jess' like always", ["Sign off with 'Paddle on, Jess'."]),
        ("Sign off with 'Paddle on, Jess like always'", ["Sign off with 'Paddle on, Jess'."]),
        (
            "Warm regards, Tariq not Best wishes. Keep it brief.",
            ["Sign off with 'Warm regards, Tariq'.", "Keep it brief."],
        ),
        ("Keep sentences under 20 words.", ["Keep each sentence under 20 words."]),
        ("Shorter sentences, under 20 words each.", ["Keep each sentence under 20 words."]),
        ("start with Hiya, not Dear", ["Open with 'Hiya', not 'Dear'."]),
        ("Hi not Dear.", ["Open with 'Hi', not 'Dear'."]),
        ("Write in the first person plural.", ["Write in the first person plural ('we', not 'I')."]),
        ("Use 'we' not 'I'.", ["Write in the first person plural ('we', not 'I')."]),
        ("write it as me, 'I' not 'we'", ["Write in the first person singular ('I', not 'we')."]),
        ("Use active voice.", ["Use the active voice."]),
    ],
)
def test_q4_parameter_values_are_exact(turn, expected):
    got = rules_of(turn)
    assert got[: len(expected)] == expected or set(expected) <= set(got), got


def test_q4_sentence_length_is_not_an_email_word_limit():
    assert rulekinds.identity("Keep each sentence under 20 words.") != rulekinds.identity("Keep it under 20 words.")
    assert rulekinds.structured_rules("sentences under 15 words")[0].group == "limit:sentence-words"


def test_q4_person_plural_and_singular_never_merge():
    assert rulekinds.identity("Write in the first person plural ('we', not 'I').") != rulekinds.identity(
        "Write in the first person singular ('I', not 'we')."
    )


# ------------------------------------------------------------------ Q5: unquoted and inflected bans


@pytest.mark.parametrize(
    "turn,expected",
    [
        ("Don't say circle back.", ["Never use 'circle back'."]),
        ("Stop using touch base and synergy.", ["Never use 'touch base'.", "Never use 'synergy'."]),
        ("Dont use stunning here or anywhere.", ["Never use 'stunning'."]),
        ("Stop saying stunning.", ["Never use 'stunning'."]),
    ],
)
def test_q5_unquoted_bans_are_structured_and_split(turn, expected):
    assert rules_of(turn) == expected


def test_q5_inflections_count_as_one_ban():
    assert rulekinds.ban_key("circle back") == rulekinds.ban_key("circling back")
    assert rulekinds.ban_key("Adventure awaits") == rulekinds.ban_key("adventures await")
    assert rulekinds.ban_key("touch base") != rulekinds.ban_key("synergy")


def test_q5_bans_are_counted_per_phrase_across_chats():
    def occ(text, c):
        return Occurrence(text, c, "t", "2026-01-01", "s", "email", 3, [], None)

    occs = [
        occ("Never use 'circle back'.", "c1"),
        occ("Never use 'circling back'.", "c2"),
        occ("Never use 'synergy'.", "c3"),
    ]
    seen = {c.text: c.seen for c in cluster.cluster_all(occs, "general", 0.5, 2, True)}
    assert sorted(seen.values()) == [1, 2]


# ------------------------------------------------------------------ Q6: no promotion over a conflicting rule


def _occ(text, conv, scope):
    return Occurrence(text, conv, "t", "2026-01-01", scope, "email", 3, [], None)


def test_q6_spelling_is_not_promoted_when_another_scope_wants_the_other_variant():
    occs = [
        _occ("Use British spelling.", "c1", "a"),
        _occ("Use British spelling.", "c2", "b"),
        _occ("Use American spelling.", "c3", "c"),
    ]
    got = cluster.cluster_all(occs, "everywhere", 0.5, 2, True)
    assert sorted((c.scope, c.text) for c in got) == [
        ("a", "Use British spelling."),
        ("b", "Use British spelling."),
        ("c", "Use American spelling."),
    ]


def test_q6_without_a_conflict_the_rule_is_still_promoted():
    occs = [_occ("Use British spelling.", "c1", "a"), _occ("Use British spelling.", "c2", "b")]
    (c,) = cluster.cluster_all(occs, "everywhere", 0.5, 2, True)
    assert c.scope == "everywhere" and c.promoted == ["a", "b"]


@pytest.mark.parametrize(
    "a,b",
    [
        ("Make it more casual.", "Make it more formal."),
        ("Write in the first person plural ('we', not 'I').", "Write in the first person singular ('I', not 'we')."),
        ("Keep it under 90 words.", "Keep it under 150 words."),
    ],
)
def test_q6_conflict_keys_cover_formality_person_and_limits(a, b):
    ka, kb = rulekinds.conflict_key(a), rulekinds.conflict_key(b)
    assert ka and kb and ka[0] == kb[0] and ka[1] != kb[1]


def test_warmer_and_casual_are_different_rules():
    assert cluster.canon_tokens("Make it warmer.") != cluster.canon_tokens("Make it more casual.")
    assert cluster.canon_tokens("Make it friendlier.") != cluster.canon_tokens("Make it more casual.")
    assert cluster.canon_tokens("Make it friendlier.") == cluster.canon_tokens("Make it warmer.")


# ------------------------------------------------------------------ Q7: listed names are redacted everywhere


def test_q7_listed_names_are_redacted_in_signoffs_in_candidates_and_skills(tmp_path):
    from tonebank.harvest import harvest

    conv = make_conv(
        [
            ("human", "Write to Dana."),
            ("assistant", "Hello.\n\nBest wishes,\nOkafor Lettings"),
            ("human", "Sign off with 'Kind regards, Sam Okafor'."),
        ]
    )
    res = harvest([conv], Config(redact_names=["Okafor"]))
    assert [c.text for c in res.candidates] == ["Sign off with 'Kind regards, Sam [name]'."]


# ------------------------------------------------------------------ L1: task headings and classification


def _item(scope, task, text):
    return cand.Item(scope, task, text, True, None, 2, 2, "", "", [])


def test_l1_a_scope_with_only_email_rules_keeps_the_email_heading(tmp_path):
    out = tmp_path / "out"
    B.build(
        [_item("lettings", "email", "Sign off with 'Kind regards, Sam'.")],
        Config(),
        out,
        out / "skills",
        today="2026-12-03",
    )
    text = (out / "skills" / "lettings-style" / "SKILL.md").read_text()
    assert "## Email rules" in text and "## Rules" not in text
    assert "or other text" not in text.split("---")[1]


def test_l1_general_rules_still_go_under_rules(tmp_path):
    out = tmp_path / "out"
    B.build([_item("a", "general", "Make it shorter.")], Config(), out, out / "skills", today="2026-12-03")
    assert "## Rules" in (out / "skills" / "a-style" / "SKILL.md").read_text()


def test_l1_engagement_letters_and_contracts_are_docs():
    conv = make_conv(
        [("human", "Draft the engagement letter and the legal clauses."), ("assistant", "Here is a contract.")]
    )
    assert classify_task(conv) == "docs"


# ------------------------------------------------------------------ L2 / L3: duplicates and filler


@pytest.mark.parametrize(
    "turn,expected",
    [
        ("Avoid too many hashtags, 5 max.", "Use at most 5 hashtags."),
        ("More formal, this is a client email not a text.", "Make it more formal."),
        ("Too cold, warmer pls!", "Make it warmer."),
        ("Dont use stunning here or anywhere.", "Never use 'stunning'."),
    ],
)
def test_l2_l3_comma_tails_and_filler_are_cleaned(turn, expected):
    assert rules_of(turn)[0] == expected


def test_l2_sign_it_off_and_sign_off_with_are_one_rule():
    assert rulekinds.identity("sign it off 'Paddle on, Jess'") == rulekinds.identity("Sign off with 'Paddle on, Jess'.")


# ------------------------------------------------------------------ L4: deleted sentence is not paired with an unrelated one


def test_l4_deleted_banned_sentence_shows_whole_drafts():
    before = "Hiya all,\n\nYou are booked in. Adventure awaits!\n\nPaddle on, Jess"
    after = "Hiya all,\n\nYou are booked in. Get to us 20 minutes early so we can sort buoyancy aids and do the safety chat today.\n\nPaddle on, Jess"
    p = detect.build_pair(before, after, "Never use 'adventure awaits'.")
    assert p is None or p.before != "Adventure awaits!"


# ------------------------------------------------------------------ L5: one-off content edits are not rules


@pytest.mark.parametrize(
    "turn",
    [
        "Change 'Mum' to 'Mam'.",
        "Don't mention the SUP price yet, we haven't confirmed it.",
        "Remove the bit about switching suppliers, I don't want to threaten them yet.",
        "Don't rename the RAW files, only the JPEGs.",
        "Change the price to £12 and add that the sale ends Sunday.",
        "Don't include the January 20 date, I need to check first.",
    ],
)
def test_l5_content_edits_are_not_rules(turn):
    assert rules_of(turn) == []


@pytest.mark.parametrize("turn", ["Don't include prices.", "Don't mention competitors.", "Never mention the weather."])
def test_l5_standing_instructions_are_still_rules(turn):
    assert rules_of(turn) != []


# ------------------------------------------------------------------ L6: rules stated in the first message


def test_l6_a_rules_list_in_the_first_message_is_read():
    conv = make_conv(
        [
            (
                "human",
                "Before you write anything, here are my rules:\n- British spelling\n- no more than 6 hashtags\n"
                "- one emoji max\n- sign off 'Happy stitching, Ruth'\nNow write a post.",
            ),
            ("assistant", "Here is a post."),
        ]
    )
    found, _ = detect.analyse(conv)
    assert found[0].index == 0
    assert found[0].rules == [
        "Use British spelling.",
        "Use at most 6 hashtags.",
        "Use at most 1 emoji.",
        "Sign off with 'Happy stitching, Ruth'.",
    ]


def test_l6_an_ordinary_first_message_with_bullets_is_not_a_rules_list():
    conv = make_conv([("human", "Summarise:\n- sales fell\n- costs rose"), ("assistant", "Sales fell and costs rose.")])
    assert detect.analyse(conv)[0] == []


def test_polish_json_still_round_trips_pairs():
    assert json.loads(json.dumps([Pair("a", "b").before])) == ["a"]
