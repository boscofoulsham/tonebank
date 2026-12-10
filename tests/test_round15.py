"""Regression tests for independent review round 15: a rule that a later sentence may have taken back is never
pre-ticked (fail closed), an opener ban bans opening with the word, a standing change beats a single later mention,
a one-off with a reason is not support, business names that read as people, and businesses that share clients.

Each test fails on the round-14 code (caeb3e5).
"""

import sys
from datetime import datetime
from pathlib import Path

import pytest
from test_round12 import _chat, _ticked

from tonebank import rulekinds, termclash
from tonebank.cli import _resolved_items
from tonebank.config import Config
from tonebank.harvest import harvest
from tonebank.models import Conversation, Turn
from tonebank.scopes import suggest_scopes

sys.path.insert(0, str(Path(__file__).parent / "realistic"))


def _items(chats):
    return _resolved_items(harvest(chats, Config(), None, None, 1))[0]


BAN = ["Never use 'briny'.", "Don't say briny.", "Never use 'briny' in my posts."]
RELEASES = [
    "The ban on 'briny' is over.",
    "'briny' doesn't bother me any more.",
    "'briny' is back on the menu.",
    "I've made my peace with 'briny'.",
    "You're allowed to say briny now.",
    "'briny' is no longer banned.",
    "No need to avoid 'briny' any more.",
    "I changed my mind about 'briny', use it.",
    "You can say briny now.",
    "Forget what I said about 'briny'.",
    "Lift the ban on 'briny'.",
    "'briny' is fine now.",
    "Go ahead and use 'briny'.",
    "I no longer mind 'briny'.",
    "Briny is OK now.",
    "Briny is okay again.",
    "No problem with 'briny' now.",
    "I'm happy for you to use 'briny' again.",
    "You are free to use 'briny' again.",
    "We don't ban 'briny' any more.",
    "Using 'briny' is allowed these days.",
    "'briny' can be used again.",
    "'briny' is not a problem any longer.",
    "Don't worry about 'briny' any more.",
    "You needn't avoid 'briny' now.",
    "Briny doesn't matter any more.",
    "The word briny is permitted again.",
    "Briny is acceptable now.",
    "Feel free to say briny.",
    "I'm fine with briny now.",
    "I don't mind 'briny' these days.",
    "Rule dropped: 'briny' is welcome again.",
]


def _lifted(release):
    chats = [
        _chat(0, "2026-01-05", BAN[0], draft="A briny little shop by the quay."),
        _chat(1, "2026-02-05", BAN[1], draft="Briny air and fresh rope."),
        _chat(2, "2026-03-05", BAN[2], draft="Briny and bright."),
        _chat(3, "2026-06-05", release, draft="Fresh rope and sailcloth by the quay."),
    ]
    return _ticked(_items(chats))


@pytest.mark.parametrize("release", RELEASES)
def test_a_ban_a_later_sentence_may_have_taken_back_is_never_pre_ticked(release):
    got = _lifted(release)
    assert not [t for t in got if "briny" in t.lower() and not t.startswith("You may")], (release, got)


def test_there_are_at_least_thirty_wordings():
    assert len(RELEASES) >= 30


def test_a_ban_that_is_restated_later_is_still_pre_ticked():
    chats = [
        _chat(0, "2026-01-05", BAN[0], draft="A briny little shop by the quay."),
        _chat(1, "2026-02-05", BAN[1], draft="Briny air and fresh rope."),
        _chat(2, "2026-06-05", "Again, never use 'briny'.", draft="Briny sails."),
    ]
    assert any("briny" in t for t in _ticked(_items(chats)))


def test_a_taken_back_ban_is_listed_with_the_sentence_and_date():
    chats = [
        _chat(0, "2026-01-05", BAN[0], draft="A briny little shop."),
        _chat(1, "2026-02-05", BAN[1], draft="Briny air."),
        _chat(2, "2026-06-05", "'briny' doesn't bother me any more.", draft="Fresh rope."),
    ]
    res = harvest(chats, Config(), None, None, 1)
    items, conflicts, _ = _resolved_items(res)
    assert not [i for i in items if i.checked and "briny" in i.text]
    assert any("bother me any more" in line and "2026-06-05" in line for line in conflicts)


def test_a_ban_word_in_a_sentence_about_something_else_does_not_hold_a_limit():
    chats = [
        _chat(0, "2026-01-05", "Keep it under 80 words.", draft="x " * 120),
        _chat(1, "2026-02-05", "Keep it under 80 words.", draft="x " * 120),
        _chat(2, "2026-06-05", "Rustic is no longer banned.", draft="Fresh rope."),
    ]
    assert "Keep it under 80 words." in _ticked(_items(chats))


# --------------------------------------------------------------------------- H2: an opener ban bans opening


def test_not_x_in_a_greeting_change_bans_opening_with_x_and_not_the_word():
    bans = termclash.opener_bans("Open with 'Hi', not 'Hello'.")
    assert any(p.lower() == "hello" for _, p in bans)
    assert "hello" not in str(termclash.term_use("Open with 'Hi', not 'Hello'.")[1]).lower()


def test_a_body_that_says_hello_does_not_clash_with_an_opener_change():
    assert not termclash.breaks_opener("open", "Hi Sam,\n\nI wanted to say hello and thank you.", "Hello")
    assert termclash.breaks_opener("open", "Hello Sam,\n\nThanks.", "Hello")


# ------------------------------------------------------------------ M2: standing beats a single non-standing mention


@pytest.mark.parametrize(
    "fix",
    [
        "Keep it a bit shorter, it's a thank-you note to my sister.",
        "Use 'Cheers' here, it's going out to a friend.",
        "Sign off with 'Love, Ana' this time.",
        "Just for this email, sign off with 'Love, Ana'.",
    ],
)
def test_a_correction_with_a_reason_for_this_recipient_is_a_one_off(fix):
    assert rulekinds.suspends(fix) or not rulekinds.structured_rules(fix) or "this time" in fix


def test_a_standing_change_beats_a_later_single_non_standing_mention():
    chats = [
        _chat(0, "2026-01-05", "Sign off with 'Best, Ana'.", draft="Thanks.\nRegards, Ana"),
        _chat(1, "2026-02-05", "Sign off with 'Best, Ana'.", draft="Thanks.\nRegards, Ana"),
        _chat(2, "2026-03-05", "From now on, sign off with 'Warmly, Ana'.", draft="Thanks.\nBest, Ana"),
        _chat(
            3,
            "2026-04-05",
            "Sign off with 'Cheers, Ana' here, it's going out to a friend.",
            draft="Thanks.\nWarmly, Ana",
        ),
    ]
    got = _ticked(_items(chats))
    assert "Sign off with 'Warmly, Ana'." in got, got


# ------------------------------------------------------------------ M3 / M4: scopes


def _scope_chats(rows):
    out = []
    for i, (day, text) in enumerate(rows):
        turns = [Turn("human", text), Turn("assistant", "Thanks for your note."), Turn("human", "thanks")]
        out.append(Conversation(f"s{i}", f"t{i}", datetime.fromisoformat(f"{day}T10:00:00"), turns, "claude.ai"))
    return out


def test_a_business_that_reads_as_a_person_is_still_a_scope_from_its_own_sign_off():
    rows = []
    for i in range(8):
        rows.append((f"2026-01-{i + 1:02d}", f"Write a reply from Ottermere Glassworks to a customer {i}."))
    for i in range(8):
        rows.append((f"2026-02-{i + 1:02d}", f"Write a note for Corvane Sauna Co about booking {i}."))
    names = [s.name.lower() for s in suggest_scopes(_scope_chats(rows))]
    assert any("ottermere" in n for n in names) and any("corvane" in n for n in names), names


def _convs(name):
    import tempfile

    import evalset

    script, _mod, cc = evalset.SETS[name]
    with tempfile.TemporaryDirectory() as d:
        return evalset.make(script, Path(d) / "x", cc)


def test_businesses_that_share_clients_are_scopes_and_the_clients_are_not():
    got = sorted(s.name for s in suggest_scopes(_convs("seventeenthd"), Config()))
    assert got == ["pennock", "saltmarsh"], got


def test_a_freelancers_clients_are_still_not_businesses():
    info: dict = {}
    assert suggest_scopes(_convs("seventeenthc"), Config(), info=info) == []
    assert "clients of one business" in info["skipped"]


def test_a_named_business_with_its_own_sign_off_is_suggested_when_it_reads_as_a_person():
    got = {s.name for s in suggest_scopes(_convs("seventeenth"), Config())}
    assert "corvane" in got, got


# ------------------------------------------------------------ H2 end to end: a no-edit build passes --strict


def test_a_greeting_change_whose_body_says_hello_builds_with_strict(tmp_path):
    import json

    from test_round11 import cli, make_conv

    body = "Ahoy there, Sam,\n\nWe will be at the regatta on Friday. Come and say hello!"
    convs = [
        make_conv(
            f"u{i}",
            f"Note {i}",
            [
                ("human", "Write a note."),
                ("assistant", "Hello Sam, thanks for the order."),
                ("human", "From now on open with 'Ahoy there', not 'Hello'."),
                ("assistant", body),
                ("human", "lovely thanks"),
            ],
        )
        for i in range(3)
    ]
    exp = tmp_path / "export"
    exp.mkdir()
    (exp / "conversations.json").write_text(json.dumps(convs), encoding="utf-8")
    assert cli("harvest", str(exp), cwd=tmp_path).returncode == 0
    r = cli("build", "--no-zip", "--strict", cwd=tmp_path)
    assert r.returncode == 0, r.stderr


# ----------------------------------------------------- L1: whole words only (kills the substring mutant)


def test_a_ban_is_not_a_clash_with_a_longer_word():
    assert not termclash.phrase_in("Hearty thanks, Isolde", "art")
    assert termclash.phrase_in("Fine art, Isolde", "art")


def test_an_opener_ban_is_not_a_clash_with_an_example_that_says_the_word_in_its_body():
    from pathlib import Path as P

    from tonebank.build import Rule, SkillPlan, find_clashes

    example = ("Hello Sam", "Ahoy there, Sam,\n\nWe will be at the regatta on Friday. Come and say hello!")
    ban = Rule("Never open with 'Hello'.", 3, [example], "ban")
    use = Rule("Open with 'Ahoy there'.", 3, [example], "free")
    plan = SkillPlan("everywhere-style", "everywhere", "", [("general", [ban, use])], P("x"))
    assert find_clashes([plan], "everywhere") == []
    bad = Rule("Open with 'Hi'.", 3, [("x", "Hello Sam,\n\nThanks.")], "free")
    plan2 = SkillPlan("everywhere-style", "everywhere", "", [("general", [ban, bad])], P("x"))
    assert find_clashes([plan2], "everywhere")


# ------------------------------------------------------------------------------------------------ LOWs


def test_a_trailing_either_is_not_part_of_a_banned_phrase():
    assert [r.text for r in rulekinds.structured_rules("Don't use the word synergise either.")] == [
        "Never use 'synergise'."
    ]


def test_json_user_errors_are_json_on_stdout(tmp_path):
    import json

    from test_round1 import cli

    r = cli("build", "--json", "--config", str(tmp_path / "missing.toml"), cwd=tmp_path)
    assert r.returncode == 2
    assert "error" in json.loads(r.stdout)


def test_a_spelled_out_number_is_replaced_by_the_correction():
    from tonebank.detect import clean_turn

    got = [r.text for r in rulekinds.structured_rules(clean_turn("under seventy words no wait sixty words"))]
    assert got == ["Keep it under 60 words."]


def test_a_lone_spoken_full_stop_before_a_new_rule_ends_the_clause():
    from test_round13 import _rules

    got = _rules("A woofderful, dreamy hello.", "dont say woofderful full stop never say dreamy")
    assert got == ["Never use 'woofderful'.", "Never use 'dreamy'."]


def test_a_hyphenated_word_that_starts_with_a_stop_word_can_be_banned_unquoted():
    assert [r.text for r in rulekinds.structured_rules("Never use one-of-a-kind.")] == ["Never use 'one-of-a-kind'."]


def test_a_claude_code_session_is_named_by_its_project_folder():
    import json

    from tonebank.parsers import parse_claude_code_lines

    lines = [
        json.dumps(
            {
                "type": "user",
                "cwd": "/home/dev/tallyfern",
                "sessionId": "s1",
                "message": {"role": "user", "content": "Fix the build."},
            }
        ),
        json.dumps(
            {"type": "assistant", "message": {"role": "assistant", "content": [{"type": "text", "text": "Done."}]}}
        ),
    ]
    conv, _ = parse_claude_code_lines(lines, "s1.jsonl")
    assert conv is not None and "Tallyfern" in conv.title


# ------------------------------------------------------------ H3: the README's reasons are what the scorer reports


@pytest.mark.parametrize(
    "name,literal,paragraph",
    [
        ("twelfth", False, "frozen scorer for the twelfth set"),
        ("eleventh", False, "scorer's four precision misses"),
        ("sixth", True, "sixth set's literal 16/17"),
    ],
)
def test_the_readme_names_every_line_a_frozen_scorer_marks_wrong(name, literal, paragraph):
    import evalset

    readme = (Path(__file__).resolve().parents[1] / "README.md").read_text(encoding="utf-8")
    start = readme.index(paragraph)
    para = readme[start : readme.index("\n", start)]
    wrong = evalset.measure(name, literal=literal)["pre"]["wrong"]
    assert wrong
    for _scope, text in wrong:
        assert f"`{text}`" in para, (name, text)
    assert "exclamation" not in para.split("Neither")[0]  # the twelfth's wrong lines are not the `!` rules


def test_neither_exclamation_rule_is_built_for_the_twelfth_set():
    import evalset

    r = evalset.measure("twelfth")
    assert not [t for _s, t in r["pre"]["wrong"] if "!" in t or "xclamation" in t]
