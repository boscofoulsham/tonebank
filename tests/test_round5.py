"""Regression tests for independent review round 5 (REVIEW-5.md, V1-V6 and L1-L7)."""

import json
import subprocess
import sys
from pathlib import Path

from tonebank.config import parse_config
from tonebank.models import Conversation, Turn
from tonebank.scopes import suggest_scopes, write_scopes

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


# ------------------------------------------------------------------ V3: replacements are not bans


# ------------------------------------------------------------------ V4: values stop at clause boundaries


# ------------------------------------------------------------------ L1, L2, L5, L6, L7


# ------------------------------------------------------------------ V1: confidence and pre-ticking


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
