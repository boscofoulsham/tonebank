"""Regression tests for independent review round 5 (REVIEW-5.md, V1-V6 and L1-L7)."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from tonebank import build as B
from tonebank import candidates as cand
from tonebank import cluster, detect, rulekinds
from tonebank.config import Config, parse_config
from tonebank.harvest import harvest
from tonebank.models import Conversation, Occurrence, Turn
from tonebank.scopes import describe, suggest_scopes, write_scopes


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


def test_v3_replacement_survives_the_build_as_its_own_rule(tmp_path):
    out = tmp_path / "out"
    items = [
        item("everywhere", "email", "Instead of 'utilize', write 'use'."),
        item("everywhere", "email", "Never use 'leverage'."),
    ]
    B.build(items, Config(), out, out / "skills", today="2026-12-03")
    text = (out / "skills" / "everywhere-style" / "SKILL.md").read_text(encoding="utf-8")
    assert "Instead of 'utilize', write 'use'." in text
    assert "Never use 'utilize'" not in text and "these words or phrases: 'utilize'" not in text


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


def test_l2_chill_and_corporate_are_formality_rules():
    assert rulekinds.conflict_key("Make it chill.") == ("formality", "informal")
    assert rulekinds.conflict_key("Avoid sounding super corporate.") == ("formality", "informal")
    assert rulekinds.conflict_key("Make it more formal.") == ("formality", "formal")
    assert cluster.canon_tokens("Make it chill.") == cluster.canon_tokens("Make it more casual.")
    assert texts("this sounds super corporate, make it chill and human") == [
        "Avoid sounding super corporate.",
        "Make it chill and human.",
    ]


def test_l5_spoken_punctuation_words_are_not_read_as_text():
    cleaned = detect.despeak("make it warmer comma and shorter full stop")
    assert "comma" not in cleaned and "full stop" not in cleaned
    assert "warmer, and shorter." in cleaned


def test_l5_spoken_punctuation_does_not_become_a_ban():
    got = texts("make it warmer comma and no em dashes full stop")
    assert got and not any("comma" in t.lower() or "full stop" in t.lower() for t in got), got


def test_l7_a_commit_subject_limit_is_its_own_kind():
    got = rulekinds.structured_rules("keep commit subject lines under 50 chars")
    assert [(r.kind, r.group) for r in got] == [("limit", "limit:subject")]
    assert got[0].text == "Keep the subject line under 50 characters."
    other = rulekinds.structured_rules("keep it under 200 characters")
    assert other[0].group != "limit:subject"
    # a body limit and a subject limit are both kept
    plans = B.collect_rules(
        [item("s", "code", got[0].text), item("s", "code", "Keep it under 200 characters.")],
        0.5,
    )
    assert len(plans[("s", "code")]) == 2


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


def _occ(text, conv, sure):
    return Occurrence(text, conv, "t" + conv, "2026-01-01", "s", "email", 3, [], None, sure)


def test_v1_a_rule_is_high_confidence_only_if_seen_in_two_chats():  # round 7: exact in one chat is not enough
    cs = cluster.cluster_all(
        [
            _occ("Never use 'leverage'.", "a", True),
            _occ("Make it warmer.", "b", False),
            _occ("Make it more punchy.", "c", False),
            _occ("Make it more punchy.", "d", False),
        ],
        "everywhere",
    )
    conf = {c.text: c.confidence for c in cs}
    assert conf["Never use 'leverage'."] == "low"
    assert conf["Make it warmer."] == "low"
    assert conf["Make it more punchy."] == "high"


def test_v1_candidates_file_ticks_only_high_confidence_and_lists_the_rest_under_review_these():
    items = [item("s", "email", "Never use 'leverage'."), item("s", "email", "Make it warmer.", 1, False, "low")]
    text = cand.render(items, {"conversations": 2}, ["s", "everywhere"])
    assert (
        text.index("- [x] Never use 'leverage'.")
        < text.index("#### Review these")
        < text.index("- [ ] Make it warmer.")
    )
    assert "  - confidence: high" in text and "  - confidence: low" in text
    back, _ = cand.parse(text)
    assert [(i.text, i.checked, i.confidence) for i in back] == [
        ("Never use 'leverage'.", True, "high"),
        ("Make it warmer.", False, "low"),
    ]


def test_v1_merge_keeps_the_users_choice_over_the_new_confidence():
    old = [item("s", "email", "Make it warmer.", 1, True, "low")]
    old[0].id = "aaaaaaaa"
    new = [item("s", "email", "Make it warmer.", 1, False, "low")]
    new[0].id = "aaaaaaaa"
    merged, matched, _ = cand.merge(old, new, 0.5)
    assert matched == 1 and merged[0].checked is True


# ------------------------------------------------------------------ V6: scopes and conflicts


def _chat(i, title, body):
    return Conversation(
        f"c{i}", title, None, [Turn("human", body), Turn("assistant", "Draft."), Turn("human", "ok")], "claude.ai"
    )


def test_v6_recurring_business_names_are_suggested_and_people_are_not():
    convs = []
    for i in range(6):
        convs.append(
            _chat(i, f"Quote {i}", f"Write a quote from Fernhollow Pottery. Hi Anna, thanks. Fernhollow Pottery {i}")
        )
    for i in range(6, 12):
        convs.append(
            _chat(i, f"Post {i}", "Write a post for Thistledown Walks about dogs. Thistledown Walks. Hi Priya")
        )
    for i in range(12, 14):
        convs.append(_chat(i, f"Odd {i}", "Write a note. Hi Priya, thanks for the lift."))
    found = suggest_scopes(convs, Config())
    names = {s.name for s in found}
    assert names == {"fernhollow", "thistledown"}, names
    assert sorted(k for s in found for k in s.keywords) == ["Fernhollow", "Thistledown"]  # no people
    assert "Found 2 likely businesses" in describe(found, len(convs))
    assert not suggest_scopes(convs[:3], Config())  # too little to say anything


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


def test_v6_build_reports_every_ticked_rule_it_leaves_out_with_both_values(tmp_path):
    out = tmp_path / "out"
    items = [
        item("everywhere", "email", "Use British spelling.", 1),
        item("everywhere", "email", "Use American spelling.", 2),
        item("everywhere", "email", "Sign off with 'Warm wishes, Isla'.", 1),
        item("everywhere", "email", "Sign off with 'Best, Sam'.", 3),
        item("everywhere", "email", "Make it shorter.", 2),
    ]
    rep = B.build(items, Config(scopes={"a": ["a"]}), out, out / "skills", today="2026-12-03")
    disputes = "\n".join(rep.disputes)
    assert "'Use American spelling.' (everywhere, email; seen in 2 chats)" in disputes
    assert "'Use British spelling.' (everywhere, email; seen in 1 chat)" in disputes
    log = (out / B.CHANGELOG).read_text(encoding="utf-8")
    assert "Conflicts to resolve" in log and "Use British spelling." in log


def test_v6_cli_build_prints_the_dropped_rule(tmp_path):
    ex = Path(__file__).resolve().parents[1] / "examples"
    conv = [
        {
            "uuid": f"u{i}",
            "name": f"Chat {i}",
            "created_at": f"2026-03-0{i}T10:00:00Z",
            "updated_at": f"2026-03-0{i}T10:00:00Z",
            "chat_messages": [
                {
                    "uuid": f"a{i}",
                    "sender": "human",
                    "text": "Write a short email about the delivery.",
                    "created_at": f"2026-03-0{i}T10:00:00Z",
                },
                {
                    "uuid": f"b{i}",
                    "sender": "assistant",
                    "text": "Dear customer, we regret the delay to the delivery of your order.",
                    "created_at": f"2026-03-0{i}T10:00:30Z",
                },
                {"uuid": f"c{i}", "sender": "human", "text": t, "created_at": f"2026-03-0{i}T10:01:00Z"},
                {
                    "uuid": f"d{i}",
                    "sender": "assistant",
                    "text": "Here is a rewrite.",
                    "created_at": f"2026-03-0{i}T10:01:30Z",
                },
            ],
        }
        for i, t in (
            (1, "Use British spelling please."),
            (2, "Use American spelling please."),
            (3, "Use British spelling please."),
            (4, "Use American spelling please."),
        )
    ]
    src = tmp_path / "export"
    src.mkdir()
    (src / "conversations.json").write_text(json.dumps(conv), encoding="utf-8")
    env = {"PYTHONPATH": str(Path(ex).parent / "src"), "PATH": "/usr/bin:/bin"}

    def run(*a):
        return subprocess.run(
            [sys.executable, "-m", "tonebank", *a], capture_output=True, text=True, cwd=tmp_path, env=env
        )

    r = run("harvest", str(src))
    assert r.returncode == 0, r.stderr
    assert "0 high-confidence rules pre-ticked" in r.stdout and "Conflicts to resolve" in r.stdout
    text = (tmp_path / "tonebank" / "candidates.md").read_text(encoding="utf-8")
    assert "## Conflicts to resolve" in text and "contradicts" in text
    assert not [ln for ln in text.splitlines() if ln.startswith("- [x]")]
    # tick both: build leaves out both, says so, and --strict fails
    (tmp_path / "tonebank" / "candidates.md").write_text(text.replace("- [ ] Use ", "- [x] Use "), encoding="utf-8")
    r = run("build", "--strict")
    assert r.returncode == 1
    assert "Conflicts to resolve" in r.stderr and "Use American spelling." in r.stderr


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
    assert "[scopes.fernhollow]" in (tmp_path / "tonebank.toml").read_text(encoding="utf-8")
    r = run("harvest", str(src), "--force")
    assert "likely business" not in r.stdout  # scopes are configured now


# ------------------------------------------------------------------ L3: different phrasings of one rule count as one


def test_l3_different_phrasings_of_the_same_ban_are_one_candidate_seen_twice():
    cs = cluster.cluster_all(
        [
            Occurrence(t, c, "t" + c, "2026-01-01", "s", "email", 3, [], None, True)
            for t, c in (
                ("Never use 'bespoke'.", "a"),
                (rulekinds.structured_rules("I'd rather you didn't say 'bespoke'")[0].text, "b"),
            )
        ],
        "everywhere",
    )
    assert len(cs) == 1 and cs[0].seen == 2


# ------------------------------------------------------------------ pipeline: pre-ticked build is precise


def test_pre_ticked_build_leaves_out_the_one_off_content_instructions():
    def conv(i, title, said):
        return Conversation(
            f"c{i}",
            title,
            None,
            [
                Turn("human", "Write an email about the order."),
                Turn("assistant", "Dear customer, your order is late."),
                Turn("human", said),
                Turn("assistant", "Done."),
            ],
            "claude.ai",
        )

    convs = [
        conv(1, "Order email one", "Never use 'synergy'. Keep it under 50 words."),
        conv(2, "Order email two", "Don't mention the kiln element actually, makes us look shoddy."),
    ]
    res = harvest(convs, parse_config({}), None, None, 1)
    by = {c.text: c.confidence for c in res.candidates}
    assert by["Never use 'synergy'."] == "low" and by["Keep it under 50 words."] == "low"  # one chat each (round 7)
    assert by["Don't mention the kiln element actually, makes us look shoddy."] == "low"
