"""Regression tests for independent review round 14 (taken-back rules, limits never promoted, one draft check in
harvest and build, whole-word clashes, one-off reasons, freelancer clients, invented test data).

Each test fails on the round-13 code (887342c).
"""

import re
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest
from test_round1 import item
from test_round12 import _chat, _items, _ticked
from test_round13 import _rules

from tonebank import build as B
from tonebank import cluster, rulekinds
from tonebank.config import Config
from tonebank.models import Occurrence
from tonebank.scopes import suggest_scopes
from tonebank.termclash import term_key

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).parent / "realistic"))
import evalset  # noqa: E402

try:  # absent on the code before review 14
    from tonebank.rulekinds import is_lift
except ImportError:  # pragma: no cover
    is_lift = None


def occ(text, chat, scope, day="2026-01-01"):
    return Occurrence(text, chat, "t" + chat, day, scope, "email", 3, [], None, True)


# ------------------------------------------------------------------ H1: a rule taken back is a change, not support


@pytest.mark.parametrize(
    "fix",
    [
        "I no longer mind 'heirloom', use it when it fits.",
        "we no longer avoid 'heirloom'",
        "You can use 'heirloom' again from now on.",
        "Feel free to use 'heirloom'.",
        "stop avoiding 'heirloom'",
        "drop the rule about 'heirloom'",
        "'heirloom' is fine now",
        "heirloom is ok now",
        "heirloom is allowed again",
        "happy for you to use 'heirloom'",
        "go ahead and use heirloom",
    ],
)
def test_taking_back_a_ban_is_read_as_lifting_it_and_never_as_a_ban(fix):
    got = [r.text for r in rulekinds.structured_rules(fix)]
    assert got == ["You may use 'heirloom' again."], got
    assert "Never use 'heirloom'." not in got


@pytest.mark.parametrize(
    "fix,text",
    [
        ("No word limit any more.", "No word limit."),
        ("Feel free to use emojis now.", "No emoji limit."),
        ("No hashtag limit any more.", "No hashtag limit."),
        ("emojis are fine now", "No emoji limit."),
        ("hashtags are ok now", "No hashtag limit."),
        ("go ahead and use emojis", "No emoji limit."),
        ("happy for you to use emojis", "No emoji limit."),
        ("you can go over the word limit now", "No word limit."),
        ("exclamation marks are allowed again", "No exclamation marks limit."),
    ],
)
def test_taking_back_a_limit_is_read_as_lifting_it(fix, text):
    assert [r.text for r in rulekinds.structured_rules(fix)] == [text]


def _ban_chats(extra):
    return [
        _chat(1, "2026-03-10", "Never use 'heirloom'."),
        _chat(2, "2026-04-10", "Never use 'heirloom'."),
        *extra,
    ]


def test_a_lifted_ban_is_retired_and_is_not_a_third_chat_for_it():
    items, conflicts, superseded = _items(_ban_chats([_chat(3, "2026-09-16", "I no longer mind 'heirloom', use it.")]))
    assert not any(i.checked and "heirloom" in i.text and i.text.startswith("Never") for i in items)
    ban = next(i for i in items if i.text.startswith("Never use") and "heirloom" in i.text)
    assert ban.seen == 2 and ban.superseded
    assert len(superseded) == 1 and not conflicts


def test_a_lifted_word_limit_retires_the_limit_and_nothing_is_built_for_it(tmp_path):
    chats = [
        _chat(1, "2026-03-10", "Keep it under 120 words."),
        _chat(2, "2026-04-10", "Keep it under 120 words."),
        _chat(3, "2026-09-16", "No word limit any more."),
    ]
    chats += [_chat(4, "2026-05-01", "Never use 'luxurious'."), _chat(5, "2026-05-02", "Never use 'luxurious'.")]
    items, _, superseded = _items(chats)
    assert not any(i.checked and "120" in i.text for i in items) and len(superseded) == 1
    B.build(items, Config(), tmp_path / "o", tmp_path / "o" / "skills", today="2026-12-04")
    body = "".join(p.read_text() for p in (tmp_path / "o").rglob("SKILL.md"))
    assert "120 words" not in body and "No word limit" not in body


def test_the_build_drops_a_ticked_ban_that_a_ticked_taking_back_replaces(tmp_path):
    ban = item("everywhere", "general", "Never use 'heirloom'.", seen=2)
    ban.first, ban.last = "2026-03-10", "2026-04-10"
    lift = item("everywhere", "general", "You may use 'heirloom' again.", seen=1)
    lift.first = lift.last = "2026-09-16"
    lift.standing = True
    keep = item("everywhere", "general", "Never use 'luxurious'.", seen=2)
    B.build([ban, lift, keep], Config(), tmp_path / "o", tmp_path / "o" / "skills", today="2026-12-04")
    body = (tmp_path / "o" / "skills" / "everywhere-style" / "SKILL.md").read_text()
    assert "heirloom" not in body and "luxurious" in body


def test_is_lift_names_the_rules_that_are_never_built():
    assert is_lift("You may use 'raw' again.") and is_lift("No emoji limit.")
    assert not is_lift("Never use 'raw'.") and not is_lift("Keep it under 90 words.")


# ------------------------------------------------------------------ H2: limits are never promoted


@pytest.mark.parametrize(
    "rule",
    [
        "Keep it under 100 words.",
        "Use at most 2 emojis.",
        "No exclamation marks.",
        "Keep each sentence under 22 words.",
    ],
)
def test_a_limit_said_in_two_scopes_is_not_promoted(rule):
    cs = cluster.cluster_all(
        [occ(rule, "a", "bakery"), occ(rule, "b", "bakery"), occ(rule, "c", "bikes"), occ(rule, "d", "bikes")],
        "everywhere",
    )
    assert not any(c.scope == "everywhere" for c in cs)
    assert sorted(c.scope for c in cs) == ["bakery", "bikes"]


def test_a_rule_that_is_not_a_limit_is_still_promoted():
    cs = cluster.cluster_all([occ("No em dashes.", "a", "bakery"), occ("No em dashes.", "b", "bikes")], "everywhere")
    assert any(c.scope == "everywhere" for c in cs)


def test_the_readme_says_limits_are_never_promoted_once():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "word, hashtag, emoji or other limits are never promoted" in readme
    assert "is promoted when no scope has a different value" not in readme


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


def test_a_ban_is_not_promoted_when_a_scope_that_asked_for_it_has_an_accepted_draft_using_it():
    occs = [occ("Never use 'tucked away'.", c, s) for c, s in (("a", "glass"), ("b", "pebble"), ("c", "rook"))]
    drafts = {"pebble": [term_key("a quiet tucked away spot by the river")], "glass": [], "rook": []}
    cs = cluster.cluster_all(occs, "everywhere", drafts=drafts)
    assert not any(c.scope == "everywhere" for c in cs)
    cs = cluster.cluster_all(occs, "everywhere", drafts={"pebble": [term_key("nothing here")], "glass": [], "rook": []})
    assert any(c.scope == "everywhere" for c in cs)


@pytest.mark.parametrize("name", sorted(evalset.SETS))
def test_a_no_edit_build_of_every_realistic_set_passes_strict(name):
    for literal in (False, True):
        clashes, disputes = evalset.strict_report(name, literal)
        assert not clashes and not disputes, (name, literal, clashes[:2], disputes[:2])


# ------------------------------------------------------------------ M1: a clash is between whole words


def test_a_sign_off_that_starts_like_a_banned_word_is_not_a_clash():
    chats = [
        _chat(1, "2026-02-03", "Never use 'buzzing'."),
        _chat(2, "2026-07-03", "Never use 'buzzing'."),
        _chat(3, "2026-06-16", "From now on sign off with Buzz soon, Ondine."),
    ]
    items, conflicts, _ = _items(chats)
    assert "Sign off with 'Buzz soon, Ondine'." in _ticked(items) and not conflicts


def test_a_sign_off_that_contains_the_banned_whole_word_is_still_a_clash():
    chats = [
        _chat(1, "2026-02-03", "Never use 'buzz'."),
        _chat(2, "2026-03-03", "Never use 'buzz'."),
        _chat(3, "2026-06-16", "Sign off with Buzz soon, Ondine."),
    ]
    _, conflicts, _ = _items(chats)
    assert conflicts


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


def test_a_one_off_chat_is_not_the_second_chat_that_replaces_a_rule():
    chats = [
        _chat(1, "2026-01-05", "I, not we."),
        _chat(2, "2026-01-12", "Use I, not we; it's just me."),
        _chat(3, "2026-03-09", "Use 'we' on this one, it's from the association."),
        _chat(4, "2026-04-10", "We, not I."),
    ]
    items, conflicts, superseded = _items(chats)
    assert not any(i.checked and "plural" in i.text for i in items) and not superseded
    assert any("NEWER" in c for c in conflicts)


# ------------------------------------------------------------------ L1, L5


def test_a_comma_list_of_bans_ending_in_a_hyphenated_phrase_keeps_every_item():
    got = _rules(
        "Our streamlined tool will empower you to grab the low-hanging fruit.",
        "Don't use streamlined, empower, low-hanging fruit.",
    )
    assert got == ["Never use 'streamlined'.", "Never use 'empower'.", "Never use 'low-hanging fruit'."]


def _convs(name):
    script, _mod, cc = evalset.SETS[name]
    with tempfile.TemporaryDirectory() as d:
        return evalset.make(script, Path(d) / "x", cc)


def test_a_freelancers_clients_are_not_suggested_as_businesses():
    info: dict = {}
    assert suggest_scopes(_convs("sixteenthc"), Config(), info=info) == []
    assert "clients of one business" in info["skipped"]


def test_businesses_with_rules_of_their_own_are_still_suggested():
    assert sorted(s.name for s in suggest_scopes(_convs("sixteenth"), Config())) == ["dunmarrow", "pikeshaw", "ysolde"]


def test_the_hint_for_several_names_mentions_the_freelancer_case():
    text = (ROOT / "src" / "tonebank" / "cli.py").read_text(encoding="utf-8")
    assert "freelancer and your rules are the same" in text


def test_rulekinds_exports_the_lift_reader():
    assert rulekinds.lift_rule("I no longer mind 'raw'")[0].kind == "lift"


def test_a_plain_go_ahead_is_not_a_taking_back():
    assert rulekinds.lift_rule("go ahead and use the second version") == []
    assert rulekinds.lift_rule("that is fine now") == []
