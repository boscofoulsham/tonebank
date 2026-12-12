"""Regression tests for independent review round 10 (polarity-aware promotion, per-export prose, names, phrasings).

Each test fails on the round-9 code (80b1565).
"""

import re
from pathlib import Path

from tonebank.config import Config, parse_config

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")


# -------------------------------------------------------------- H1: a ban is not promoted over a rule that needs the word


BAN = "Never use 'rustic'."


# -------------------------------------------------------------- H1: build warns about a clash, and --strict fails


CFG = {"scopes": {"reverie": {"keywords": ["Reverie"]}}}


# -------------------------------------------------------------- L7: no reviewer's invented names in source or docs

# Distinctive names from every earlier reviewer's generator (and my own sets), kept here so the guard works on a
# machine that has none of the reviewers' files. Ordinary English words that a reviewer also used as a name
# ("Kettle", "Bramble") are in ORDINARY: they may stay in the word lists, but not in prose, comments or examples.
REVIEWER_NAMES = [
    "Tillwise",
    "Großmann",
    "Bałtyk",
    "Rêverie",
    "Kjærholm",
    "Wiesław",
    "Rotalo",
    "Søndergård",
    "Wrenfield",
    "Quennell",
    "Tarnwick",
    "Corvo",
    "Tallyhook",
    "Kovač",
    "Halvard",
    "Pocketroster",
    "Orrin",
    "Ottersby",
    "Cobaltline",
    "Brightmoor",
    "Quillfeather",
    "Vellichor",
    "Lanternfall",
    "Thistledown",
    "Quillmark",
    "Ostravel",
    "Fernhollow",
    "Fernhill",
    "Tidewater",
    "PayNest",
    "LedgerLoop",
    "Mapleview",
    "Northfield",
    "Ostrander",
    "Hägglund",
    "Zieliński",
    "Marrowgate",
    "Maelgwn",
    "Altamira",
    "Bjørnvik",
    "Kołodziej",
    "Pellwick",
    "Dashly",
]
ORDINARY = ["Kettle", "Bramble"]
_BLOCK = re.compile(r'_words\("""(?:.|\n)*?"""\)')
_NAME_LINE = re.compile(r"^[-*|\s]*\*{0,2}[A-Z]\s+(?P<name>[A-ZÀ-ÞĀ-ſ][^()*+—|]{3,40}?)\s*(?:\(|\*\*|\+|—|\||$)", re.M)
_PRODUCT = re.compile(r"product\s+\**(?P<p>[A-ZÀ-ÞĀ-ſ][\wÀ-ÿĀ-ſ]+)")


def _guarded_files():
    files = list((ROOT / "src").rglob("*.py")) + [ROOT / "README.md", ROOT / "CHANGELOG.md"]
    files += list((ROOT / "examples").glob("*.toml"))
    return files


def _flat(path):
    from tonebank.textfold import ascii_letters

    text = path.read_text(encoding="utf-8")
    if path.suffix == ".py":
        text = _BLOCK.sub("", text)  # the dictionary of ordinary words
    return ascii_letters(text).lower()


def test_ordinary_words_that_were_a_reviewers_business_name_are_not_used_as_examples():
    for p in _guarded_files():
        text = _flat(p)
        for n in ORDINARY:
            assert n.lower() not in text, (p.name, n)


# -------------------------------------------------------------- L1-L5: phrasings

DRAFT = (
    "Hello valued customer,\n\nWe are thrilled to share our bespoke merchant service, a game-changer! "
    "Just checking in.\n\nBest regards,\nThe team"
)


# -------------------------------------------------------------- L6: scope keywords


def _convs(rows):
    from tonebank.models import Conversation, Turn

    return [
        Conversation(f"c{i}", t, None, [Turn("human", x), Turn("assistant", "Ok.")], "claude.ai")
        for i, (t, x) in enumerate(rows)
    ]


FILL = [(f"Misc {i}", "Explain compound interest simply.") for i in range(8)]


def test_scopes_prefers_the_distinctive_name_over_name_plus_descriptor():
    from tonebank.scopes import suggest_scopes

    rows = [(f"Kjærholm Signs quote {i}", "Quote for Kjærholm Signs, a pub fascia.") for i in range(4)]
    rows += [("A note", "write a thank you from kjærholm to the pub")]
    got = suggest_scopes(_convs(rows + FILL), Config())
    assert [(s.name, s.keywords) for s in got] == [("kjaerholm", ["Kjærholm"])]
    cfg = parse_config({"scopes": {"kjaerholm": {"keywords": got[0].keywords}}})
    from tonebank import classify

    assert classify.assign_scope(_convs([("x", "thanks from kjærholm")])[0], cfg) == "kjaerholm"
    assert classify.assign_scope(_convs([("x", "thanks from KJAERHOLM")])[0], cfg) == "kjaerholm"


def test_scopes_never_writes_a_generic_phrase_beside_the_name():
    from tonebank.scopes import suggest_scopes

    rows = [(f"Rêverie Supper Club menu {i}", "Menu for Rêverie Supper Club on Friday.") for i in range(4)]
    rows += [(f"Supper club note {i}", "write a note for the supper club") for i in range(2)]
    got = suggest_scopes(_convs(rows + FILL), Config())
    assert len(got) == 1
    assert all("supper" not in k.lower() for k in got[0].keywords), got[0].keywords
    assert "Rêverie" in got[0].keywords


def test_a_keyword_of_ordinary_words_alone_is_generic():
    from tonebank.scopes import _generic

    assert _generic("Supper Club") and _generic("Cake Shop") and _generic("Coffee Roasters")
    assert not _generic("Kjærholm Signs") and not _generic("Rêverie") and not _generic("Magpie")
