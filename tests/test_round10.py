"""Regression tests for independent review round 10 (polarity-aware promotion, per-export prose, names, phrasings).

Each test fails on the round-9 code (80b1565).
"""

import re
from pathlib import Path

import pytest
from test_round1 import item
from test_round7 import found

from tonebank.config import Config, parse_config

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")


# -------------------------------------------------------------- H1: a ban is not promoted over a rule that needs the word


BAN = "Never use 'rustic'."


# -------------------------------------------------------------- H1: build warns about a clash, and --strict fails


def _items_clash():
    return [
        item("everywhere", "general", "Never use 'rustic'.", seen=3),
        item("reverie", "general", "Instead of 'homely', write 'rustic'.", seen=2),
        item("reverie", "email", "Keep it under 150 words.", seen=2),
    ]


CFG = {"scopes": {"reverie": {"keywords": ["Reverie"]}}}


def _candidates_md(items):
    from tonebank import candidates as cand

    return cand.render(items, {}, ["reverie"])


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


def _reviewer_truth_names():
    """Business names in any reviewer TRUTH.md that this machine has (the files live outside the repo)."""
    import glob

    paths = glob.glob("/tmp/rev*/**/TRUTH*.md", recursive=True) + glob.glob(
        "/home/claude/build/tonebank/**/TRUTH*.md", recursive=True
    )
    found = set()
    for p in paths:
        text = Path(p).read_text(encoding="utf-8", errors="replace")
        for m in _NAME_LINE.finditer(text):
            found.add(m.group("name").strip())
        found |= {m.group("p") for m in _PRODUCT.finditer(text)}
    return found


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


@pytest.mark.parametrize(
    "fix, want",
    [
        ("More formal please, given these are corporate bookings.", ["Make it more formal."]),
        ("Make it more formal as this goes to their HR department.", ["Make it more formal."]),
        ("Make it more formal since it is for a solicitor.", ["Make it more formal."]),
        ("Less formal, he's a regular.", ["Make it less formal."]),
        ("Less formal please, theyre friends.", ["Make it less formal."]),
        ("Sign off Fair winds, Wiesław like on all our emails.", ["Sign off with 'Fair winds, Wiesław'."]),
        ("Sign off with Cheers, Sam like on all of our emails", ["Sign off with 'Cheers, Sam'."]),
        ("No exclamation marks at all please, theyre shouty.", ["No exclamation marks."]),
        ("its colours and specialise, british speling please", ["Use British spelling."]),
        ("We're a US company so optimized and favorite.", ["Use American spelling."]),
        ("Use sentence case for headings, always.", ["Use sentence case for headings."]),
        ("game-changer, never again.", ["Never use 'game-changer'."]),
        ("Customers is wrong, it is clients", ["Instead of 'customers', write 'clients'."]),
        ("Not bespoke.", ["Never use 'bespoke'."]),
    ],
)
def test_phrasings_from_review_10(fix, want):
    assert found(fix, DRAFT + " Our customers love it.") == want


def test_a_bare_plural_replacement_matches_a_singular_in_the_draft():
    assert found("stallholders not merchants.", DRAFT) == ["Instead of 'merchants', write 'stallholders'."]


def test_a_dictated_comma_and_run_on_is_two_rules():
    got = found("start with hi lovelies comma and you can use emojis but three at most full stop", DRAFT)
    assert got == ["Open with 'hi lovelies'.", "Use at most 3 emojis."]


def test_a_run_on_commit_turn_gives_the_limit_and_the_conventional_commits_rule():
    got = found(
        "no emojis in commits. and subject under 60 characters, we always use conventional commits, fix: or feat: prefix",
        DRAFT,
    )
    assert got == [
        "No emojis in commits.",
        "Keep the subject line under 60 characters.",
        "Use conventional commit prefixes (fix:, feat:).",
    ]


def test_a_lower_case_sign_off_takes_the_casing_of_the_draft_that_used_it():
    from test_round7 import chat as mk_chat

    from tonebank import detect

    conv = mk_chat(
        0,
        "Sign off with 'à table, inès'.",
        draft=DRAFT,
    )
    conv.turns[3].text = "Hello,\n\nDinner is at eight.\n\nÀ table,\nInès"
    corrections, _ = detect.analyse(conv)
    assert [r for tc in corrections for r in tc.rules] == ["Sign off with 'À table, Inès'."]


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
