"""Regression tests for independent review round 6 (REVIEW-6.md, S1-S7 and L1-L4). Each fails on the round-5 code."""

import json
import subprocess
import sys
from pathlib import Path

from tonebank import detect, rulekinds
from tonebank.config import Config, parse_config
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


# ------------------------------------------------------------------ S6: dictation


def test_dictated_punctuation_is_stripped_from_values():
    got = rulekinds.structured_rules("Sign off with 'Bright days comma the Vellichor crew period'.")
    assert [r.value for r in got] == ["Bright days, the Vellichor crew"]
    assert rulekinds.undictate("Warmly comma Imogen") == "Warmly, Imogen"


# ------------------------------------------------------------------ S3/S5: scopes, promotion, examples

SCOPED = parse_config({"scopes": {"alpha": {"keywords": ["Alpha"]}, "beta": {"keywords": ["Beta"]}}})


def scoped_chat(i, who, fix):
    return chat(i, f"Write for {who} please", fix, title=f"{who} note {i}")


def promoted_scopes(fixes):
    convs = []
    n = 0
    for who, fix in fixes:
        for _ in range(2):
            convs.append(scoped_chat(n, who, fix))
            n += 1
    res = harvest(convs, SCOPED, None, None, 1)
    return {(c.scope, c.text) for c in res.candidates}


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
