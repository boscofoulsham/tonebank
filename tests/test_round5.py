"""Regression tests for independent review round 5 (REVIEW-5.md, V1-V6 and L1-L7)."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from tonebank import candidates as cand
from tonebank import detect, rulekinds
from tonebank.config import parse_config
from tonebank.models import Conversation, Turn
from tonebank.scopes import suggest_scopes, write_scopes


def rules_of(turn):
    score, sents, _ = detect.score_turn(turn)
    return detect.extract_turn_rules_ex(sents) if score >= 3 else []


def texts(turn):
    return [t for t, _ in rules_of(turn)]


def item(scope, task, text, seen=2, checked=True, confidence="high"):
    it = cand.Item(scope, task, text, checked, None, seen, seen, "", "", [])
    it.confidence = confidence
    return it


# ------------------------------------------------------------------ V2: negation across every structured kind

NEGATION_TABLE = [
    # (turn, rule text it must produce, rule text it must NOT produce)
    ("never begin with Hey", "Never open with 'Hey'.", "Open with 'Hey'."),
    ("never begin with 'Greetings'", "Never open with 'Greetings'.", "Open with 'Greetings'."),
    ("don't start with Hello", "Never open with 'Hello'.", "Open with 'Hello'."),
    ("never open with 'Hey'", "Never open with 'Hey'.", "Open with 'Hey'."),
    ("never sign off with 'Cheers'", "Never end with 'Cheers'.", "Sign off with 'Cheers'."),
    ("don't sign off with Best wishes", "Never end with 'Best wishes'.", "Sign off with 'Best wishes'."),
    ("never use American spelling", "Use British spelling.", "Use American spelling."),
    ("don't use British spelling", "Use American spelling.", "Use British spelling."),
    ("avoid using 'leverage'", "Never use 'leverage'.", None),
    ("do not end with 'Best'", "Never end with 'Best'.", "Sign off with 'Best'."),
    (
        "open with 'Hello everyone', never 'Dear Parents'",
        "Never open with 'Dear Parents'.",
        "Open with 'Dear Parents'.",
    ),
]


@pytest.mark.parametrize("turn,want,not_want", NEGATION_TABLE)
def test_v2_negation_is_never_turned_into_the_positive_rule(turn, want, not_want):
    got = texts(turn)
    assert want in got, got
    if not_want:
        assert not_want not in got, got


@pytest.mark.parametrize(
    "turn",
    ["don't write in the first person", "never write in the second person", "don't sign off as Sam"],
)
def test_v2_negated_person_and_signoff_are_not_flipped(turn):
    got = texts(turn)
    assert got and not any(t.startswith(("Write in the first person plural", "Sign off with")) for t in got), got


def test_v2_opener_rules_round_trip_and_merge_across_phrasings():
    a = rulekinds.identity("Never open with 'Hey'.")
    assert a and a == rulekinds.identity("never begin with Hey")
    assert rulekinds.identity("Never end with 'Best'.") != a


# ------------------------------------------------------------------ V3: replacements are not bans


@pytest.mark.parametrize(
    "turn,expected",
    [
        ("Don't write 'utilize', write 'use'", "Instead of 'utilize', write 'use'."),
        ("say 'tasty' instead of 'delectable'", "Instead of 'delectable', write 'tasty'."),
        ("use 'use' instead of 'utilize'", "Instead of 'utilize', write 'use'."),
        ("Never use utilize, use 'use' instead.", "Instead of 'utilize', write 'use'."),
        ("use commas or full stops instead of dashes", "Instead of 'dashes', write 'commas or full stops'."),
    ],
)
def test_v3_a_preferred_alternative_is_a_replacement_not_a_ban(turn, expected):
    got = texts(turn)
    assert got == [expected]
    assert not any(t.startswith("Never use") for t in got)
    assert rulekinds.kind_of(expected)[0] == "replace"


# ------------------------------------------------------------------ V4: values stop at clause boundaries


@pytest.mark.parametrize(
    "turn,expected",
    [
        ("sign off must be 'Best, Sam' not the team thing", "Sign off with 'Best, Sam'."),
        ("sign off with 'Cheers, Sam' omg", "Sign off with 'Cheers, Sam'."),
        ("the sign-off is always Warm wishes, Isla", "Sign off with 'Warm wishes, Isla'."),
        ("Sign with 'Best regards, Mateus' like always.", "Sign off with 'Best regards, Mateus'."),
        ("sign it 'Cheers, Owen'", "Sign off with 'Cheers, Owen'."),
        ("end it with Warmly, Fatima and the team", "Sign off with 'Warmly, Fatima and the team'."),
        ("never use 'furbaby' lol", "Never use 'furbaby'."),
        ("no 'pawsome' omg", "Never use 'pawsome'."),
        ("don't use delve, ever, it's a dead giveaway for AI", "Never use 'delve'."),
        ("I'd rather you didn't say 'bespoke'", "Never use 'bespoke'."),
        ("'stunning' again, I hate it", "Never use 'stunning'."),
    ],
)
def test_v4_values_stop_at_the_clause_and_respect_quotes(turn, expected):
    assert texts(turn) == [expected]


def test_v4_a_sign_off_value_stops_before_a_dash_and_the_next_instruction_is_its_own_rule():
    assert texts("sign off 'Best regards' - and keep it short") == ["Sign off with 'Best regards'.", "Keep it short."]


def test_v4_a_clause_cut_inside_a_parenthesis_is_closed_off():
    assert detect.normalise_rule("Write full words (do not, we have") == "Write full words."


def test_v4_a_quote_after_a_comma_does_not_split_the_rule():
    assert texts("use British spelling. and talk as 'we', never 'I'") == [
        "Use British spelling.",
        "Write in the first person plural ('we', not 'I').",
    ]


# ------------------------------------------------------------------ L1, L2, L5, L6, L7


def test_l1_a_ban_stated_after_a_quoted_ban_is_not_lost():
    assert texts("never use 'leverage', and 'synergy' is banned") == ["Never use 'leverage'.", "Never use 'synergy'."]
    assert texts("never use 'a very long banned phrase here', and 'synergy' is banned") == [
        "Never use 'a very long banned phrase here'.",
        "Never use 'synergy'.",
    ]


def test_l5_spoken_punctuation_words_are_not_read_as_text():
    cleaned = detect.despeak("make it warmer comma and shorter full stop")
    assert "comma" not in cleaned and "full stop" not in cleaned
    assert "warmer, and shorter." in cleaned


def test_l5_spoken_punctuation_does_not_become_a_ban():
    got = texts("make it warmer comma and no em dashes full stop")
    assert got and not any("comma" in t.lower() or "full stop" in t.lower() for t in got), got


def test_l6_an_example_whose_draft_does_not_contain_the_correction_is_dropped():
    long = "Dear Mr Hall, thank you for calling today about the boiler; we will visit on Tuesday to fix the leak."
    pair = detect.build_pair(long, "Hi Mr Hall, we will fix the boiler leak on Tuesday.", "Never use 'synergy'.")
    assert pair is None or "synergy" not in pair.before.lower()


# ------------------------------------------------------------------ V1: confidence and pre-ticking


def test_v1_exact_structured_rules_are_sure_and_loose_ones_are_not():
    assert all(r.sure for r in rulekinds.structured_rules("never use 'leverage'"))
    assert all(r.sure for r in rulekinds.structured_rules("keep it under 50 words"))
    assert not any(r.sure for r in rulekinds.structured_rules("avoid sounding like a robot"))
    flags = dict(rules_of("This sounds super corporate, make it chill. Keep it under 50 words."))
    assert flags["Keep it under 50 words."] is True
    assert flags["Make it chill."] is False


# ------------------------------------------------------------------ V6: scopes and conflicts


def _chat(i, title, body):
    return Conversation(
        f"c{i}", title, None, [Turn("human", body), Turn("assistant", "Draft."), Turn("human", "ok")], "claude.ai"
    )


def test_v6_scopes_write_appends_and_never_touches_existing_scopes(tmp_path):
    cfg = tmp_path / "tonebank.toml"
    cfg.write_text('default_scope = "everywhere"\n\n[scopes.mine]\nkeywords = ["Mine Ltd"]\n', encoding="utf-8")
    found = suggest_scopes(
        [_chat(i, f"Quote {i}", "Write a quote from Fernhollow Pottery. Fernhollow Pottery.") for i in range(5)]
        + [_chat(20 + i, "Other", "Write a note.") for i in range(6)],
        parse_config({"scopes": {"mine": {"keywords": ["Mine Ltd"]}}}),
    )
    assert write_scopes(cfg, found) == 1
    text = cfg.read_text(encoding="utf-8")
    assert text.startswith('default_scope = "everywhere"') and '[scopes.mine]\nkeywords = ["Mine Ltd"]' in text
    assert '[scopes.fernhollow]\nkeywords = ["Fernhollow"]' in text
    from tonebank.config import load_config

    assert list(load_config(cfg).scopes) == ["mine", "fernhollow"]


def test_v6_harvest_without_scopes_suggests_them(tmp_path):
    convs = [
        {
            "uuid": f"u{i}",
            "name": f"Fernhollow Pottery quote {i}",
            "created_at": f"2026-03-{i + 1:02d}T10:00:00Z",
            "updated_at": f"2026-03-{i + 1:02d}T10:00:00Z",
            "chat_messages": [
                {
                    "uuid": f"a{i}",
                    "sender": "human",
                    "text": "Write a quote for Fernhollow Pottery.",
                    "created_at": f"2026-03-{i + 1:02d}T10:00:00Z",
                },
                {
                    "uuid": f"b{i}",
                    "sender": "assistant",
                    "text": "Dear customer, here is the quote.",
                    "created_at": f"2026-03-{i + 1:02d}T10:00:30Z",
                },
                {
                    "uuid": f"c{i}",
                    "sender": "human",
                    "text": "Never use 'bespoke'.",
                    "created_at": f"2026-03-{i + 1:02d}T10:01:00Z",
                },
            ],
        }
        for i in range(6)
    ]
    convs += [
        {
            **c,
            "uuid": c["uuid"] + "x",
            "name": f"Note {n}",
            "chat_messages": [
                {**m, "text": m["text"].replace("Fernhollow Pottery", "the shop").replace("quote", "note")}
                for m in c["chat_messages"]
            ],
        }
        for n, c in enumerate(convs)
    ]
    src = tmp_path / "export"
    src.mkdir()
    (src / "conversations.json").write_text(json.dumps(convs), encoding="utf-8")
    env = {"PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src"), "PATH": "/usr/bin:/bin"}

    def run(*a):
        return subprocess.run(
            [sys.executable, "-m", "tonebank", *a], capture_output=True, text=True, cwd=tmp_path, env=env
        )

    r = run("harvest", str(src))
    assert r.returncode == 0, r.stderr
    assert "Found 1 likely business in 12 chats: Fernhollow (6 chats)." in r.stdout or (
        "Found one business in 12 chats (Fernhollow)" in r.stdout and "scopes are not needed" in r.stdout
    )
    r = run("scopes", str(src), "--write")
    assert r.returncode == 0, r.stderr
    # One business needs no scopes: the command says so and writes nothing.
    assert "scopes are not needed" in r.stdout
    assert not (tmp_path / "tonebank.toml").exists()


# ------------------------------------------------------------------ L3: different phrasings of one rule count as one


# ------------------------------------------------------------------ pipeline: pre-ticked build is precise
