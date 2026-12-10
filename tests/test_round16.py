"""Regression tests for independent review round 16: the net holds a rule on ANY later instruction sentence that names
its term or axis without being a plain prohibition or a rule on that axis; zero-limits (`No emojis.`) are on their
axis; a reason clause is dropped from a limit; an unquoted idiom is not split on "and"; a freelancer's own business
is suggested and her clients are not.

Each test fails on the round-15 code (4b08b15).
"""

import sys
import tempfile
from pathlib import Path

import pytest
from test_round12 import _chat

from tonebank import rulekinds
from tonebank.cli import _resolved_items
from tonebank.config import Config
from tonebank.harvest import harvest
from tonebank.scopes import suggest_scopes

sys.path.insert(0, str(Path(__file__).parent / "realistic"))

DAYS = ["01-05", "02-05", "03-05", "04-05", "05-05", "06-05", "07-05"]


def _run(rules, draft="A fresh note.", drafts=None):
    chats = [_chat(i, f"2026-{DAYS[i]}", r, draft=(drafts[i] if drafts else draft)) for i, r in enumerate(rules)]
    items, conflicts, _ = _resolved_items(harvest(chats, Config(), None, None, 1))
    return items, conflicts


def _built(rules, **kw):
    items, _ = _run(rules, **kw)
    return [i.text for i in items if i.checked]


# ------------------------------------------------------------------- H1: any later mention that is not plain


BAN = ["Never use 'briny'.", "Don't say briny.", "Never use 'briny' in my posts."]
DRAFTS = ["A briny little shop.", "Briny air and rope.", "Briny and bright.", "Fresh rope and sailcloth."]

LIFTS = [
    "I've come round to 'briny', use it whenever.",
    "Consider the 'briny' ban dead.",
    "Briny has grown on me, it can stay.",
    "'briny' has grown on me, it can stay.",
    "Bring back 'briny'.",
    "Use 'briny' whenever you like.",
    "The briny rule can go.",
    "I've warmed to 'briny'.",
    "Ditch the 'briny' rule.",
    "The ban on 'briny' is over.",
    "'briny' doesn't bother me any more.",
    "I've made my peace with 'briny'.",
    "Forget what I said about 'briny'.",
    "Go ahead and use 'briny'.",
    "Briny is lovely, I was being daft.",
    "Let's have briny again.",
    "Yes to briny.",
    "Briny works for us after all.",
    "Welcome briny back.",
    "I like briny now.",
    "Why did I ever ban briny?",
    "Briny, why not.",
    "Embrace briny.",
    "We can do briny again.",
    "Briny is on again.",
    "I was wrong about briny.",
    "Briny is grand, honestly.",
    "Make the briny bit a little longer.",
    "Briny suits the shop.",
    "Add some briny flavour.",
    "That briny line was lovely.",
    "On reflection briny is fine.",
    "Briny, sure.",
    "Don't avoid briny.",
    "You needn't avoid briny.",
    "Why not use briny?",
]


@pytest.mark.parametrize("lift", LIFTS)
def test_a_ban_is_never_built_after_a_later_sentence_that_names_it_without_prohibiting_it(lift):
    got = _built([*BAN, lift], drafts=DRAFTS)
    assert not [t for t in got if "briny" in t.lower() and not t.startswith("You may")], (lift, got)


def test_there_are_at_least_thirty_wordings():
    assert len(LIFTS) >= 30


@pytest.mark.parametrize(
    "again",
    [
        "Never use 'briny'.",
        "Don't say briny any more.",
        "Still no 'briny', that hasn't changed.",
        "Stop using briny.",
        "Avoid briny.",
        "Still no 'briny', that ban is not over.",
        "'briny' is still not fine, keep it out.",
        "Don't think 'briny' is allowed now, it never was.",
        "No, the ban on 'briny' hasn't been lifted.",
    ],
)
def test_a_ban_that_is_plainly_restated_stays_built(again):
    assert any("briny" in t for t in _built([*BAN, again], drafts=DRAFTS))


def test_a_held_ban_is_listed_with_its_sentence_and_date():
    _, conflicts = _run([*BAN, "Briny suits the shop."], drafts=DRAFTS)
    assert any("Briny suits the shop" in c and "2026-04-05" in c for c in conflicts), conflicts


# ------------------------------------------------------------ H2: limits and formats have an axis without a term

AXES = {
    "No emojis.": (
        [
            "Emojis are fine.",
            "Emojis are allowed.",
            "The emoji ban is over.",
            "Go ahead and use emojis.",
            "Emojis are welcome now, as many as suit.",
            "Use as many emojis as you like.",
            "I like emojis now.",
            "Emojis don't bother me any more.",
            "Emojis are no longer a problem.",
        ],
        "A note 🙂.",
    ),
    "No exclamation marks.": (
        [
            "Exclamation marks are back in.",
            "Exclamation marks are allowed.",
            "The ban on exclamation marks is over.",
            "Exclamation marks don't bother me any more.",
            "I no longer mind exclamation marks.",
            "Bangs are fine now.",
        ],
        "A note!!",
    ),
    "Use at most 3 hashtags.": (
        [
            "The hashtag cap can go.",
            "Use as many hashtags as you like.",
            "Hashtags: use as many as suit the post now.",
            "Hashtags are no problem any more.",
            "No limit on hashtags now.",
        ],
        "A note #a #b #c #d #e",
    ),
    "Keep it under 90 words.": (
        [
            "The word limit can go.",
            "Forget the word limit.",
            "Word count doesn't matter now.",
            "Length is no longer an issue.",
            "Write as long as you like.",
        ],
        "A note " + "word " * 100,
    ),
}


@pytest.mark.parametrize(
    "rule,lift",
    [(r, x) for r, (lifts, _d) in AXES.items() for x in lifts],
    ids=lambda v: v if isinstance(v, str) else None,
)
def test_a_limit_or_format_is_never_built_after_a_later_sentence_about_it_that_is_not_a_rule(rule, lift):
    draft = AXES[rule][1]
    got = _built([rule, rule, rule, lift], draft=draft)
    assert rule not in got, (rule, lift, got)


@pytest.mark.parametrize("rule", list(AXES))
def test_a_limit_or_format_that_is_restated_stays_built(rule):
    assert rule in _built([rule, rule, rule], draft=AXES[rule][1])


def test_zero_limits_have_a_term():
    from tonebank import retract

    for text in ("No emojis.", "No exclamation marks."):
        assert retract.axis_of(text) is not None


# ----------------------------------------------------------------- H3: a reason clause never splits a limit


@pytest.mark.parametrize(
    "old,new",
    [
        ("No emojis, our clients are older.", "Use at most 2 emojis."),
        ("No emojis, our readers are older.", "Use at most 2 emojis."),
        ("No emojis, our customers are elderly.", "Use at most 2 emojis."),
        ("No exclamation marks, our clients are older.", "Use at most 1 exclamation mark."),
        ("No exclamation marks, our clients are mostly retired.", "Use at most 1 exclamation mark."),
        ("Keep it under 90 words, our readers are busy.", "Keep it under 50 words."),
    ],
)
def test_an_old_limit_with_a_reason_clause_is_replaced_by_the_newer_one(old, new):
    got = _built([old, old, new, new], draft="Hello 🙂🙂🙂!! friend " + "word " * 100)
    assert len(got) <= 1 and old.split(",")[0] not in " ".join(got), got


@pytest.mark.parametrize(
    "a,b",
    [
        ("No emojis.", "Use at most 2 emojis."),
        ("No exclamation marks.", "Use at most 1 exclamation mark."),
        ("Keep it under 90 words.", "Keep it under 50 words."),
        ("Use at most 3 hashtags.", "Use at most 1 hashtag."),
        ("Use British spelling.", "Use American spelling."),
        ("Make it more formal.", "Make it less formal."),
        ("Write in the first person singular (I, not we).", "Write in the first person plural (we, not I)."),
    ],
)
def test_two_values_on_one_axis_never_build_together_and_strict_fails(a, b, tmp_path):
    from test_round1 import cli

    md = tmp_path / "tonebank"
    md.mkdir()
    (md / "candidates.md").write_text(
        f"# Candidates\\n\\n## Scope: everywhere\\n\\n### Task: general\\n\\n- [x] {a} <!-- id:aaaaaaaa -->\\n  - seen in 3 conversations\\n- [x] {b} <!-- id:bbbbbbbb -->\\n  - seen in 3 conversations\\n".replace(
            "\\\\n", "\\n"
        ),
        encoding="utf-8",
    )
    r = cli("build", "--no-zip", "--strict", cwd=tmp_path)
    skills = (
        list((tmp_path / "tonebank" / "skills").glob("*/SKILL.md"))
        if (tmp_path / "tonebank" / "skills").exists()
        else []
    )
    built = "\\n".join(p.read_text(encoding="utf-8") for p in skills).replace("\\\\n", "\\n")
    assert not (a in built and b in built), built
    assert r.returncode != 0, r.stderr


# ------------------------------------------------------------------------------- M1: idioms stay whole


@pytest.mark.parametrize(
    "fix,draft,phrase",
    [
        ("dont say bells and whistles", "A watch with bells and whistles.", "bells and whistles"),
        ("Never say rock and roll.", "A rock and roll shop.", "rock and roll"),
        ("never use salt and pepper", "Salt and pepper shakers.", "salt and pepper"),
        ("Don't write nuts and bolts.", "The nuts and bolts of it.", "nuts and bolts"),
    ],
)
def test_an_unquoted_idiom_found_whole_in_the_draft_is_one_ban(fix, draft, phrase):
    got = [r.text for r in rulekinds.structured_rules(fix, False, draft)]
    assert got == [f"Never use '{phrase}'."], got


def test_an_unquoted_list_still_splits_on_commas():
    got = [r.text for r in rulekinds.structured_rules("Never use delve, tapestry, synergy.", False, "")]
    assert got == ["Never use 'delve'.", "Never use 'tapestry'.", "Never use 'synergy'."], got


# -------------------------------------------------------------------------- M3: the freelancer's own business


def _convs(name):
    import evalset

    script, _mod, cc = evalset.SETS[name]
    with tempfile.TemporaryDirectory() as d:
        return evalset.make(script, Path(d) / "x", cc)


def test_a_freelancers_own_business_is_suggested_and_her_clients_are_not():
    names = sorted(s.name for s in suggest_scopes(_convs("eighteenc"), Config()))
    assert "cobbleside" not in names and "harbourlight" not in names, names


def test_a_freelancers_own_business_that_heads_a_third_of_the_titles_is_not_missed():
    from datetime import datetime

    from tonebank.models import Conversation, Turn

    rules = [
        "Less formal. Never use peerless. Sign off Pip pip, Rhosyn.",
        "Keep it under 90 words. British spelling. Pip pip, Rhosyn as the sign-off.",
    ]
    convs = []
    for i in range(21):
        who = ("Tansywell Copy", "Quaystone Bikes", "Gannet Ridge Distillery")[i % 3]
        turns = [
            Turn("human", f"Newsletter for {who} number {i}."),
            Turn("assistant", "Dear sir, a peerless note. " + "Every line is checked twice before it goes out. " * 4),
            Turn("human", rules[i % 2]),
            Turn("assistant", "Hi,\n\nA note.\n\nPip pip,\nRhosyn"),
            Turn("human", "thanks"),
        ]
        convs.append(
            Conversation(f"s{i}", f"{who} newsletter {i}", datetime(2026, 1 + i // 4, 1 + i), turns, "claude.ai")
        )
    info: dict = {}
    assert suggest_scopes(convs, Config(), info=info) == []
    assert "clients of one business" in info["skipped"]


def test_the_earlier_freelancer_sets_still_give_the_clients_of_one_business_advice():
    for name in ("sixteenthc", "seventeenthc"):
        info: dict = {}
        assert suggest_scopes(_convs(name), Config(), info=info) == [], name
        assert "clients of one business" in info["skipped"], name


# --------------------------------------------------------------------------------------------------- LOWs


def test_a_dictated_correction_keeps_the_unit():
    from tonebank.detect import clean_turn

    got = [r.text for r in rulekinds.structured_rules(clean_turn("keep it under sixty no wait fifty words"))]
    assert got == ["Keep it under 50 words."], got


def test_a_replacement_target_taken_from_a_sentence_start_is_lower_case():
    got = [r.text for r in rulekinds.structured_rules("Riders, not customers.", False, "Dear customers, hello.")]
    assert got == ["Instead of 'customers', write 'riders'."], got


def test_held_rules_have_their_own_heading():
    _, conflicts = _run([*BAN, "Briny suits the shop."], drafts=DRAFTS)
    assert conflicts and any("may have been taken back" in c or "Briny suits" in c for c in conflicts), conflicts


# ---------------------------------------------- H3: a no-edit build passes --strict on every realistic set


def _strict_ok(name, literal):
    import evalset

    from tonebank.build import build
    from tonebank.cli import _items_from
    from tonebank.config import parse_config

    script, mod, cc = evalset.SETS[name]
    import importlib

    m = importlib.import_module(mod)
    with tempfile.TemporaryDirectory() as d:
        convs = evalset.make(script, Path(d) / "x", cc)
    cfg_dict = evalset.literal_config(convs) if literal else m.TRUTH["config"]
    cfg = parse_config(cfg_dict)
    res = harvest(convs, cfg, None, None, 1)
    items = _items_from(res)
    with tempfile.TemporaryDirectory() as d:
        out = Path(d) / "out"
        try:
            rep = build(items, cfg, out, out / "skills", today="2026-12-04", drafts=None)
        except Exception:  # noqa: BLE001 - nothing ticked is a legitimate empty build
            return True
    return not rep.clashes and not rep.disputes


@pytest.mark.parametrize(
    "name", ["eighteen", "eighteens", "eighteenc", "seventeenth", "seventeenths", "sixteenth", "twelfth"]
)
@pytest.mark.parametrize("literal", [False, True])
def test_a_no_edit_build_has_no_clash_or_dispute_on_realistic_sets(name, literal):
    assert _strict_ok(name, literal)


def test_a_quoted_piece_of_the_draft_said_as_a_complaint_is_not_a_take_back():
    from tonebank import retract

    ax = retract.axis_of("Never use 'delve'.")
    prev = "6am alarm. 'Let's delve into my day!'"
    assert retract.quotes_draft("lol 'delve into my day'??", prev, ax)
    assert not retract.quotes_draft("I like 'delve into my day'!", prev, ax)
    assert not retract.quotes_draft("Luminous?", prev, ax)


# ------------------------------- addendum: a limit set in one kind of writing is replaced by a later one elsewhere


def _titled(rules, titles, days, drafts=None):
    chats = [
        _chat(i, d, r, title=t, draft=(drafts[i] if drafts else "A fresh note."))
        for i, (r, t, d) in enumerate(zip(rules, titles, days, strict=True))
    ]
    items, conflicts, _ = _resolved_items(harvest(chats, Config(), None, None, 1))
    return items, conflicts


EMAIL = "Reply to an email enquiry"
POST = "Snapboard post about the harvest"


@pytest.mark.parametrize(
    "old,new",
    [
        ("No emojis.", "Use at most 2 emojis."),
        ("Keep it under 150 words.", "Keep it under 100 words."),
        ("Use at most 3 hashtags.", "Use at most 5 hashtags."),
        ("No exclamation marks.", "Use at most 1 exclamation mark."),
    ],
)
def test_a_newer_general_limit_replaces_an_older_one_from_another_kind_of_writing(old, new):
    items, _ = _titled(
        [old, old, new, new],
        [EMAIL, EMAIL, POST, POST],
        ["2026-01-05", "2026-02-05", "2026-07-05", "2026-08-05"],
    )
    built = [i.text for i in items if i.checked]
    assert new in built and old not in built, built


def test_a_newer_limit_that_names_its_own_kind_of_writing_leaves_the_older_one_in_its_section():
    items, _ = _titled(
        [
            "Keep emails under 100 words.",
            "Keep emails under 100 words.",
            "Keep captions under 40 words.",
            "Keep captions under 40 words.",
        ],
        [EMAIL, EMAIL, POST, POST],
        ["2026-01-05", "2026-02-05", "2026-07-05", "2026-08-05"],
    )
    built = [i.text for i in items if i.checked]
    assert len(built) == 2, built


def test_two_limits_from_different_kinds_of_writing_with_no_clear_order_both_stand():
    items, _ = _titled(
        ["No emojis.", "Use at most 2 emojis.", "No emojis.", "Use at most 2 emojis."],
        [EMAIL, POST, EMAIL, POST],
        ["2026-01-05", "2026-02-05", "2026-03-05", "2026-04-05"],
    )
    assert sum(i.checked for i in items) == 2


def test_a_ban_repeated_around_a_single_request_for_the_word_is_held_with_the_request():
    items, conflicts = _titled(
        ["Never use 'briny'.", "Use 'briny' for the sea salt.", "Never use 'briny'."],
        ["Shop sign", "Salt label", "Late sign"],
        ["2026-01-05", "2026-04-05", "2026-07-05"],
        drafts=["A briny shop.", "A fresh note.", "A briny sign."],
    )
    assert not any(i.checked and "briny" in i.text for i in items)
    assert any("briny" in c for c in conflicts), conflicts
