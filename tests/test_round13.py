"""Regression tests for independent review round 13 (openers against bans, one recency policy, scope simulation,
privacy of the repository).

Each test fails on the round-12 code (e770947).
"""

import hashlib
import re
import subprocess
from pathlib import Path

from tonebank.config import Config
from tonebank.models import Conversation, Turn
from tonebank.scopes import suggest_scopes

ROOT = Path(__file__).resolve().parents[1]


def _rules(draft, fix):
    conv = Conversation(
        "x",
        "t",
        None,
        [Turn("human", "write a note"), Turn("assistant", draft), Turn("human", fix), Turn("assistant", "Ok.")],
        "claude.ai",
    )
    from tonebank.detect import analyse

    found, _ = analyse(conv, 3)
    return [r for tc in found for r in tc.rules]


# ------------------------------------------------------------------ H2, M2, M3: one policy for newer rules


# ------------------------------------------------------------------ H3, L2, L3: phrasings


# ------------------------------------------------------------------ M4, M5: scopes are simulated before they are suggested


def _chats_of(business, client, n_business=8, n_client=4, n_other=3):
    chats = []
    for i in range(n_business):
        with_client = i < n_client
        said = f"Write a note for {business}" + (f" about the {client} order." if with_client else ".")
        chats.append(
            Conversation(
                f"b{i}",
                f"{business} note {i}" + (f" for {client}" if with_client else ""),
                None,
                [
                    Turn("human", said),
                    Turn("assistant", "Dear all."),
                    Turn("human", "Less formal."),
                    Turn("assistant", "Hi."),
                ],
                "claude.ai",
            )
        )
    for i in range(n_other):
        chats.append(
            Conversation(
                f"o{i}",
                f"Recipe {i}",
                None,
                [Turn("human", "A recipe for soup."), Turn("assistant", "Boil it.")],
                "claude.ai",
            )
        )
    return chats


def test_a_client_that_is_only_mentioned_inside_one_business_is_not_a_second_scope():
    info: dict = {}
    found = suggest_scopes(_chats_of("Saltcrest Bakery", "Larkspindle Press"), Config(), info=info)
    assert not any("Larkspindle" in " ".join(s.keywords) for s in found)
    assert len(found) <= 1


def test_one_business_is_never_told_to_add_scopes():
    found = suggest_scopes(_chats_of("Saltcrest Bakery", "Larkspindle Press"), Config())
    assert len(found) <= 1  # a lone suggestion means "one business": the CLI writes nothing for it


# ------------------------------------------------------------------ fixture place names

_DISALLOWED_WORD_HASHES = {
    "b9612660d6b879f8513b86964b6ad94294151b12c7361ff637897cb26c206231",
    "1cd0c6e75ea988b96b2fc05cda5b7b93152664c773f5a39a6c29f0abddba59e4",
}


def _tracked_files():
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split("\n")
    return [ROOT / p for p in out if p and (ROOT / p).is_file() and not p.endswith((".png", ".gz"))]


def test_fixture_place_names_allowlist():
    seen = []
    for f in _tracked_files():
        for w in set(re.findall(r"[a-z]+", f.read_text(encoding="utf-8", errors="ignore").lower())):
            if hashlib.sha256(w.encode()).hexdigest() in _DISALLOWED_WORD_HASHES:
                seen.append((f.name, hashlib.sha256(w.encode()).hexdigest()[:8]))
    assert not seen


def test_fixture_street_names_allowlist():
    street = re.compile(r"\b(?:ul|ulica|ulice|rue|via|strasse|straße)\.?\s+[A-ZŁŚŻ][a-zł]+")
    hits = [
        f.name
        for f in _tracked_files()
        if f.suffix in (".py", ".json", ".md") and street.search(f.read_text(encoding="utf-8", errors="ignore"))
    ]
    assert not hits
