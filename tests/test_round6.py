"""Regression tests for independent review round 6 (REVIEW-6.md, S1-S7 and L1-L4). Each fails on the round-5 code."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

from tonebank import build as B
from tonebank import candidates as cand
from tonebank import cluster, detect, rulekinds
from tonebank.classify import assign_scope
from tonebank.cli import _items_from
from tonebank.config import UNSCOPED, Config, parse_config
from tonebank.harvest import harvest
from tonebank.models import Conversation, Turn
from tonebank.scopes import suggest_scopes

DRAFT = (
    "Dear guest, it was a game-changing epic adventure of a lifetime, our supporters and instructors loved the "
    "handmade customers journey! Nestled in the heart of Wexmoor, we elevate every stay. Seamless. #travel #bath 🙂 "
    "Per my last email, I hope this finds you well."
)


def chat(i, first, fix, title=None):
    return Conversation(
        f"c{i}",
        title or f"Chat {i}",
        None,
        [
            Turn("human", first),
            Turn("assistant", DRAFT),
            Turn("human", fix),
            Turn("assistant", "Done."),
            Turn("human", "ok"),
        ],
        "claude.ai",
    )


def twice(sentence, cfg=None):
    convs = [
        chat(0, "Write a note about the spring sale.", sentence),
        chat(1, "Draft a post about the autumn tour.", sentence),
    ]
    return harvest(convs, cfg or Config(), None, None, 1)


# ------------------------------------------------------------------ S1/S2: recall

RECURRING = [
    "Say backers not supporters.",
    "Use guides not instructors.",
    "Customers not guests please.",
    "Write 'clients' instead of 'customers'.",
    "No game-changing anywhere.",
    "No adventure of a lifetime.",
    "No nestled in the heart of.",
    "Max 3 hashtags.",
    "2 emojis max.",
    "1 exclamation mark max.",
    "5 sentences max.",
    "3 paragraphs max.",
    "Under 120 words please.",
    "Always sign off with 'Bright days comma the Vellichor crew'.",
    "Please never mention the Pelican Cove permit again.",
    "The Ningvale factory must not be named, ever.",
    "Keep the April figures out of this.",
    "Don't touch the checkout component.",
    "Make the opening warmer and shorter.",
    "More concise, and cut the hype.",
    "Drop the hashtags.",
    "Skip 'per my last email'.",
    "That sounds too salesy for our clients.",
    "Use plain English, no jargon.",
    "Speak to the reader as you, not as the customer.",
    "Contractions are fine, use them.",
    "Stop opening with 'Dear'.",
    "I never want the word seamless.",
    "Spell it colour, not color.",
    "Lead with the price, then the story.",
]


def test_every_rule_shaped_sentence_said_in_two_chats_reaches_candidates():
    missing = []
    for s in RECURRING:
        res = twice(s)
        if not res.candidates or not any(c.seen >= 2 for c in res.candidates):
            missing.append(s)
    assert not missing, missing


@pytest.mark.parametrize(
    "said,expect",
    [
        ("Say backers not supporters.", "backers"),
        ("Use guides not instructors.", "guides"),
        ("Write 'clients' instead of 'customers'.", "clients"),
        ("No game-changing anywhere.", "game-changing"),
        ("No nestled in the heart of.", "nestled in the heart of"),
        ("No adventure of a lifetime.", "adventure of a lifetime"),
        ("Max 3 hashtags.", "3 hashtags"),
        ("2 emojis max.", "2 emojis"),
        ("5 sentences max.", "5 sentences"),
        ("3 paragraphs max.", "3 paragraphs"),
    ],
)
def test_shapes_that_round_five_missed_are_structured(said, expect):
    texts = [c.text.lower() for c in twice(said).candidates]
    assert any(expect in t for t in texts), texts


def test_bare_no_needs_the_phrase_to_be_in_the_draft():
    texts = [c.text for c in twice("No spaghetti in the copy.").candidates]
    assert not any(t.startswith("Never use 'spaghetti") for t in texts)


def test_phrase_counted_per_phrase_across_chats_with_normalisation():
    convs = [
        chat(0, "Note one", "Never use 'game-changing'."),
        chat(1, "Note two", "No game changing, please."),
        chat(2, "Note three", "Drop 'Game-Changing'."),
    ]
    res = harvest(convs, Config(), None, None, 1)
    ban = [c for c in res.candidates if "game" in c.text.lower()]
    assert ban and max(c.seen for c in ban) == 3 and ban[0].confidence == "high"


# ------------------------------------------------------------------ S6: dictation


def test_dictated_punctuation_is_stripped_from_values():
    got = rulekinds.structured_rules("Sign off with 'Bright days comma the Vellichor crew period'.")
    assert [r.value for r in got] == ["Bright days, the Vellichor crew"]
    assert rulekinds.undictate("Warmly comma Imogen") == "Warmly, Imogen"


def test_clean_value_wins_a_tie_over_the_dictated_one():
    def it(text):
        x = cand.Item("a", "email", text, True, None, 2, 2, "", "", [])
        x.confidence = "high"
        return x

    groups = B.collect_rules(
        [it("Sign off with 'Bright days comma the crew'."), it("Sign off with 'Bright days, the crew'.")], 0.5
    )
    texts = [r.text for plan in groups.values() for r in plan]
    assert any("Bright days, the crew" in t for t in texts)
    assert not any("comma" in t for t in texts)


# ------------------------------------------------------------------ S3/S5: scopes, promotion, examples

SCOPED = parse_config({"scopes": {"alpha": {"keywords": ["Alpha"]}, "beta": {"keywords": ["Beta"]}}})


def scoped_chat(i, who, fix):
    return chat(i, f"Write for {who} please", fix, title=f"{who} note {i}")


def test_unmatched_chats_are_unscoped_and_never_ticked():
    c = Conversation("x", "Tarnholt weekend", None, [Turn("human", "Plan a weekend")], "claude.ai")
    assert assign_scope(c, SCOPED) == UNSCOPED
    assert assign_scope(c, Config()) == "everywhere"
    convs = [chat(i, "Plan a weekend in Tarnholt", "Never use 'seamless'.", title="Tarnholt") for i in range(3)]
    res = harvest(convs, SCOPED, None, None, 1)
    assert res.candidates and all(c.scope == UNSCOPED for c in res.candidates)
    assert not any(it.checked for it in _items_from(res))
    assert "unscoped" in SCOPED.scope_order()


def test_unscoped_section_is_explained_and_has_no_review_heading():
    convs = [chat(i, "Plan a weekend in Tarnholt", "Never use 'seamless'.", title="Tarnholt") for i in range(2)]
    res = harvest(convs, SCOPED, None, None, 1)
    text = cand.render(_items_from(res), res.stats(), SCOPED.scope_order())
    sec = text.split("## Scope: unscoped", 1)[1]
    assert "matched none of your scopes" in sec and "#### Review these" not in sec
    items, _ = cand.parse(text)
    assert [i.scope for i in items] == [UNSCOPED] * len(items)


def promoted_scopes(fixes):
    convs = []
    n = 0
    for who, fix in fixes:
        for _ in range(2):
            convs.append(scoped_chat(n, who, fix))
            n += 1
    res = harvest(convs, SCOPED, None, None, 1)
    return {(c.scope, c.text) for c in res.candidates}


def test_a_rule_in_two_scopes_is_promoted_to_everywhere():
    got = promoted_scopes([("Alpha", "Never use 'seamless'."), ("Beta", "Never use 'seamless'.")])
    assert ("everywhere", "Never use 'seamless'.") in got


@pytest.mark.parametrize(
    "a,b",
    [
        ("No emojis.", "Use at most 2 emojis."),
        ("No hashtags.", "Use at most 3 hashtags."),
        ("Use British spelling.", "Use American spelling."),
        ("Write in the first person singular ('I', not 'we').", "Write in the first person plural ('we', not 'I')."),
        ("Make it more formal.", "Make it less formal."),
    ],
)
def test_no_promotion_when_any_scope_has_a_conflicting_rule(a, b):
    got = promoted_scopes([("Alpha", a), ("Beta", a), ("Beta", b)])
    assert not [t for s, t in got if s == "everywhere"], got


def test_one_scope_alone_never_promotes():
    got = promoted_scopes([("Alpha", "Never use 'seamless'.")])
    assert not [t for s, t in got if s == "everywhere"]


@pytest.mark.parametrize("fix", ["Sign off with 'Warmly, Imogen'.", "Open with 'Hello'.", "Never open with 'Dear'."])
def test_greetings_and_signoffs_never_go_to_everywhere(fix):
    got = promoted_scopes([("Alpha", fix), ("Beta", fix)])
    assert not [t for s, t in got if s == "everywhere"], got
    assert all(p in cluster.NEVER_PROMOTED for p in ("signoff:", "greeting:", "opener:"))


def test_everywhere_skill_examples_never_hold_greetings_or_signoffs(tmp_path):
    def it(scope, text, ex):
        x = cand.Item(scope, "email", text, True, None, 3, 3, "", "", [cand.Pair(*ex)])
        x.confidence = "high"
        return x

    pair = (
        "Dear guest, we are delighted to say seamless. With warmest regards, Spoke & Chain",
        "Hi, no. Thanks, Sam",
    )
    items = [
        it("everywhere", "Never use 'seamless'.", pair),
        it("alpha", "Use at most 2 emojis.", ("a", "b")),
    ]
    cfg = SCOPED
    B.build(items, cfg, tmp_path / "out", tmp_path / "skills", today="2026-12-04")
    text = (tmp_path / "skills" / "everywhere-style" / "SKILL.md").read_text(encoding="utf-8")
    assert "Dear guest" not in text and "regards" not in text


# ------------------------------------------------------------------ S4: scopes


def names_chat(i, body, title):
    return Conversation(f"s{i}", title, None, [Turn("human", body), Turn("assistant", "Draft.")], "claude.ai")


def test_scopes_find_businesses_from_signoffs_and_titles_and_skip_people_places_and_closings():
    convs = []
    for i in range(6):
        convs.append(
            names_chat(
                i,
                "Write a reply. Hi Marcus, thanks. Sign off: Warmly, the Zephyra team. We are in Wexmoor.",
                f"Zephyra reply {i}",
            )
        )
    for i in range(6, 12):
        convs.append(
            names_chat(
                i,
                "Bright days, Imogen at Quillwood. Product Mossbell is new. Hello Anna, Wexmoor again.",
                f"Quillwood post {i}",
            )
        )
        convs.append(names_chat(i + 10, "Mossbell launch. Quillwood crew here. Hi Priya.", f"Mossbell note {i}"))
    for i in range(24, 28):
        convs.append(names_chat(i, "Bright days. Meeting with Marcus in Wexmoor.", f"Plans {i}"))
    found = suggest_scopes(convs, Config())
    kws = [k for s in found for k in s.keywords]
    assert any("Zephyra" in k for k in kws) and any("Quillwood" in k for k in kws), kws
    for bad in ("Marcus", "Imogen", "Anna", "Priya", "Wexmoor", "Roll", "Warmly", "Hello", "Hi"):
        assert bad not in kws, (bad, kws)
    # a product and its company turn up in the same chats: one scope
    assert any({"Quillwood", "Mossbell"} <= set(s.keywords) for s in found), [s.keywords for s in found]


def test_scopes_keep_the_shortest_common_form():
    convs = [
        names_chat(i, "Write a post for Tidewater Kayak Tours. Tidewater is open.", f"Tidewater Kayak Tours post {i}")
        for i in range(6)
    ]
    convs += [
        names_chat(10 + i, "Tidewater Kayak Tours: another post. Tidewater Kayak Tours.", f"Tidewater note {i}")
        for i in range(4)
    ]
    convs += [names_chat(20 + i, "Write a thing.", f"Other {i}") for i in range(12)]
    found = suggest_scopes(convs, Config())
    assert [s.keywords for s in found] == [["Tidewater"]], [s.keywords for s in found]


def test_scopes_module_has_no_hard_coded_test_data_names():
    src = Path(__file__).resolve().parents[1] / "src" / "tonebank"
    text = (src / "scopes.py").read_text(encoding="utf-8")
    assert (
        "Hannah" not in text and "Imogen" not in text
    )  # no names in the logic; the general lists live in wordlists.py
    text += (src / "wordlists.py").read_text(encoding="utf-8")
    for word in (
        "Quillfeather",
        "Vellichor",
        "Tidewater",
        "Brightmoor",
        "Ostravel",
        "Thistledown",
        "Fernhollow",
    ):
        assert word not in text, word


# ------------------------------------------------------------------ L1: examples


def test_a_short_unrelated_sentence_is_not_shown_as_the_after():
    before = "Welcome aboard. We are delighted to offer a game-changing tour. Book now. Thanks, Sam."
    after = "Welcome aboard. We run a tour. Book now. Thanks, Sam."
    p = detect.build_pair(before, after, "Never use 'game-changing'.")
    assert p is not None and "game-changing" in p.before
    assert (
        p.after != "Thanks, Sam."
        and detect._jac(detect._words(p.before), detect._words(p.after)) >= 0.2
        or p.before.startswith("Welcome")
    )


def test_examples_of_one_rule_do_not_repeat_the_same_draft():
    pair = cand.Pair("Hello. This is seamless, truly seamless.", "Hello. This works.")
    convs = [chat(i, "Write a note", "Never use 'seamless'.") for i in range(3)]
    res = harvest(convs, Config(), None, None, 1)
    for c in res.candidates:
        befores = [e.before.removesuffix("...") for e in c.examples]
        assert len(set(befores)) == len(befores)
    assert pair


# ------------------------------------------------------------------ L3: messages


def run(tmp, *a):
    env = {"PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src"), "PATH": "/usr/bin:/bin"}
    return subprocess.run([sys.executable, "-m", "tonebank", *a], capture_output=True, text=True, cwd=tmp, env=env)


def write_export(tmp):
    convs = []
    for i in range(12):
        who = "Zephyra Studio" if i < 6 else "Quillwood Press"
        convs.append(
            {
                "uuid": f"u{i}",
                "name": f"{who} post {i}",
                "created_at": "2026-03-01T10:00:00Z",
                "chat_messages": [
                    {
                        "sender": "human",
                        "text": f"Write a post for {who}. {who} again.",
                        "created_at": "2026-03-01T10:00:00Z",
                    },
                    {"sender": "assistant", "text": "Draft one.", "created_at": "2026-03-01T10:01:00Z"},
                ],
            }
        )
    src = tmp / "export"
    src.mkdir()
    (src / "conversations.json").write_text(json.dumps(convs), encoding="utf-8")
    return src


def test_scopes_write_says_run_harvest_not_again_when_harvest_never_ran(tmp_path):
    src = write_export(tmp_path)
    r = run(tmp_path, "scopes", str(src), "--write")
    assert r.returncode == 0, r.stderr
    assert "then run `tonebank harvest`." in r.stdout and "again" not in r.stdout.splitlines()[-1]
    (tmp_path / "tonebank.toml").unlink()
    r = run(tmp_path, "harvest", str(src))
    assert r.returncode == 0, r.stderr
    r = run(tmp_path, "scopes", str(src), "--write")
    assert "then re-run `tonebank harvest --merge`." in r.stdout


def test_a_conflicting_rule_from_an_unscoped_chat_also_blocks_promotion():
    convs = [scoped_chat(i, who, "Use American spelling.") for i, who in enumerate(["Alpha", "Alpha", "Beta", "Beta"])]
    convs += [chat(10 + i, "Plan a weekend", "Use British spelling.", title="Tarnholt trip") for i in range(2)]
    got = {(c.scope, c.text) for c in harvest(convs, SCOPED, None, None, 1).candidates}
    assert ("alpha", "Use American spelling.") in got and ("unscoped", "Use British spelling.") in got
    assert not [t for s, t in got if s == "everywhere"], got


def test_ticked_unscoped_rule_builds_its_own_skill_and_never_the_everywhere_one(tmp_path):
    def it(scope, text):
        x = cand.Item(scope, "general", text, True, None, 2, 2, "", "", [])
        x.confidence = "low"
        return x

    items = [it(UNSCOPED, "Never use 'seamless'."), it("alpha", "Use at most 2 emojis.")]
    B.build(items, SCOPED, tmp_path / "out", tmp_path / "skills", today="2026-12-04")
    names = sorted(p.parent.name for p in (tmp_path / "skills").glob("*/SKILL.md"))
    assert names == ["alpha-style", "unscoped-style"], names


def test_a_signoff_or_greeting_moved_to_everywhere_by_hand_is_left_out_with_a_note(tmp_path):
    def it(text):
        x = cand.Item("everywhere", "email", text, True, None, 3, 3, "", "", [])
        x.confidence = "high"
        return x

    items = [
        it("Sign off with 'Warmly, Imogen'."),
        it("Open with 'Hello'."),
        it("Never use 'seamless'."),
        cand.Item("alpha", "email", "Use at most 2 emojis.", True, None, 2, 2, "", "", []),
    ]
    B.build(items, SCOPED, tmp_path / "out", tmp_path / "skills", today="2026-12-04")
    text = (tmp_path / "skills" / "everywhere-style" / "SKILL.md").read_text(encoding="utf-8")
    assert "seamless" in text and "Warmly" not in text and "Hello" not in text
    changelog = (tmp_path / "out" / "BUILD-CHANGELOG.md").read_text(encoding="utf-8")
    assert "left out of the everywhere skill" in changelog
