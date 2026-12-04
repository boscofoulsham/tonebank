"""Regression tests for independent review round 10 (polarity-aware promotion, per-export prose, names, phrasings).

Each test fails on the round-9 code (80b1565).
"""

import json
import re
import sys
from pathlib import Path

import pytest
from test_round1 import cli, item
from test_round7 import found

from tonebank import build as B
from tonebank import cluster
from tonebank.config import Config, parse_config
from tonebank.models import Occurrence, Pair

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")


# -------------------------------------------------------------- H1: a ban is not promoted over a rule that needs the word


def _occ(text, scope, i, after=None):
    pair = Pair("draft", after) if after else None
    return Occurrence(text, f"{scope}{i}", "t", "2026-01-01", scope, "email", 5, ["no"], pair, True, False, False)


def _shared(occs, text):
    got = cluster.cluster_all(occs, "everywhere", 0.5)
    return [c.scope for c in got if c.text == text]


BAN = "Never use 'rustic'."


@pytest.mark.parametrize(
    "needs",
    [
        "Instead of 'homely', write 'rustic'.",  # the reviewer's case
        "Sign off with 'Rustic Bakes, Ines'.",  # a sign-off that contains it
        "Open with 'Rustic greetings'.",  # a greeting that contains it
        "Use 'rustic charm' in every caption.",  # a quoted "use X"
        "Instead of 'plain', write 'rustic oak'.",  # a replacement whose target contains it
    ],
)
def test_a_ban_is_not_promoted_when_another_scope_requires_the_word(needs):
    occs = [_occ(BAN, "a", 1), _occ(BAN, "b", 2), _occ(needs, "c", 3)]
    assert _shared(occs, BAN) == ["a", "b"]


def test_the_same_ban_is_promoted_when_nobody_needs_the_word():
    occs = [_occ(BAN, "a", 1), _occ(BAN, "b", 2), _occ("Instead of 'homely', write 'cosy'.", "c", 3)]
    assert _shared(occs, BAN) == ["everywhere"]


def test_a_ban_is_not_promoted_when_another_scopes_drafts_use_the_word():
    occs = [
        _occ(BAN, "a", 1),
        _occ(BAN, "b", 2),
        _occ("Use British spelling.", "c", 3, after="Our rustic loaves are baked daily."),
    ]
    assert _shared(occs, BAN) == ["a", "b"]


def test_a_replacement_is_not_promoted_when_a_third_scope_bans_its_target_word():
    rep = "Instead of 'homely', write 'rustic'."
    occs = [_occ(rep, "a", 1), _occ(rep, "b", 2), _occ(BAN, "c", 3)]
    assert _shared(occs, rep) == ["a", "b"]


def test_a_replacement_is_not_promoted_when_a_third_scope_uses_the_word_it_removes():
    rep = "Instead of 'homely', write 'rustic'."
    occs = [_occ(rep, "a", 1), _occ(rep, "b", 2), _occ("Sign off with 'Homely Bakes'.", "c", 3)]
    assert _shared(occs, rep) == ["a", "b"]


def test_a_ban_the_unscoped_chats_need_is_not_promoted_either():
    occs = [_occ(BAN, "a", 1), _occ(BAN, "b", 2), _occ("Instead of 'homely', write 'rustic'.", "unscoped", 3)]
    assert _shared(occs, BAN) == ["a", "b"]


def test_the_reviewers_export_does_not_put_rustic_in_everywhere():
    sys.path.insert(0, str(Path(__file__).parent))
    from realistic import evalset

    skills = evalset.skills_of("rev10", literal=True)
    flat = [r for r in skills.get("everywhere", [])]
    assert not any("rustic" in r for r in flat), flat
    assert any("jaw-dropping" in r for r in flat) and any("as per my previous email" in r for r in flat)
    assert any("Never use 'rustic'" in r or "'rustic'" in r for r in skills.get("kjaerholm", []))
    assert any("Instead of 'homely', write 'rustic'" in r for r in skills.get("reverie", []))


# -------------------------------------------------------------- H1: build warns about a clash, and --strict fails


def _items_clash():
    return [
        item("everywhere", "general", "Never use 'rustic'.", seen=3),
        item("reverie", "general", "Instead of 'homely', write 'rustic'.", seen=2),
        item("reverie", "email", "Keep it under 150 words.", seen=2),
    ]


CFG = {"scopes": {"reverie": {"keywords": ["Reverie"]}}}


def test_build_reports_a_word_banned_in_one_skill_and_asked_for_in_another(tmp_path):
    rep = B.build(
        _items_clash(),
        parse_config(CFG),
        tmp_path / "out",
        tmp_path / "out" / "skills",
        today="2026-12-03",
    )
    assert len(rep.clashes) == 1
    assert "'rustic'" in rep.clashes[0] and "everywhere-style" in rep.clashes[0] and "reverie-style" in rep.clashes[0]


@pytest.mark.parametrize(
    "ban_scope, other",
    [
        ("everywhere", "Sign off with 'Rustic Bakes, Ines'."),
        ("everywhere", "Open with 'Rustic greetings'."),
        ("reverie", "Use 'rustic charm' in every caption."),
    ],
)
def test_build_clash_variants(tmp_path, ban_scope, other):
    items = [item(ban_scope, "general", BAN, seen=3), item("reverie", "email", other, seen=2)]
    rep = B.build(items, parse_config(CFG), tmp_path / "out", tmp_path / "out" / "skills", today="2026-12-03")
    if ban_scope == "reverie":  # one skill that bans and asks for the word: neither is built (round 12)
        assert rep.disputes and "rustic" in rep.disputes[0]
        assert not any("rustic" in p.read_text() for p in (tmp_path / "out" / "skills").glob("*/SKILL.md"))
    else:
        assert rep.clashes and "'rustic'" in rep.clashes[0]


def test_a_ban_in_one_business_and_a_requirement_in_another_is_not_a_clash(tmp_path):
    cfg = parse_config({"scopes": {"reverie": {"keywords": ["Reverie"]}, "kjaer": {"keywords": ["Kjaer"]}}})
    items = [item("kjaer", "general", BAN, seen=2), item("reverie", "general", "Instead of 'homely', write 'rustic'.")]
    rep = B.build(items, cfg, tmp_path / "out", tmp_path / "out" / "skills", today="2026-12-03")
    assert rep.clashes == []


def test_a_banned_word_in_a_shown_example_is_a_clash(tmp_path):
    ex = [Pair("Our homely loaves", "Our rustic loaves")]
    items = [item("reverie", "general", BAN, seen=2, examples=ex)]
    rep = B.build(items, parse_config(CFG), tmp_path / "out", tmp_path / "out" / "skills", today="2026-12-03")
    assert any("example" in c for c in rep.clashes)


def test_strict_exits_non_zero_on_a_clash_and_zero_without_it(tmp_path):
    cfg = tmp_path / "tonebank.toml"
    cfg.write_text('[scopes.reverie]\nkeywords = ["Reverie"]\n', encoding="utf-8")
    out = tmp_path / "out"
    out.mkdir()
    (out / "candidates.md").write_text(_candidates_md(_items_clash()), encoding="utf-8")
    bad = cli("build", "--config", str(cfg), "--out", str(out), "--no-zip", "--strict", cwd=tmp_path)
    assert bad.returncode == 1, bad.stderr
    assert "warning: 'rustic' is banned" in bad.stderr
    lax = cli("build", "--config", str(cfg), "--out", str(out), "--no-zip", "--force", cwd=tmp_path)
    assert lax.returncode == 0 and "warning: 'rustic' is banned" in lax.stderr
    ok = tmp_path / "ok"
    ok.mkdir()
    (ok / "candidates.md").write_text(_candidates_md(_items_clash()[1:]), encoding="utf-8")
    fine = cli("build", "--config", str(cfg), "--out", str(ok), "--no-zip", "--strict", cwd=tmp_path)
    assert fine.returncode == 0, fine.stderr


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


def test_no_reviewer_or_business_name_from_any_truth_file_is_in_the_source_or_docs():
    from tonebank.textfold import ascii_letters

    names = set(REVIEWER_NAMES) | _reviewer_truth_names()
    for f in (ROOT / "tests" / "realistic").glob("*_truth.json"):
        for sc in json.loads(f.read_text(encoding="utf-8"))["config"]["scopes"].values():
            names |= {k for k in sc["keywords"] if len(k) >= 5 and k[0].isupper()}
    # names that are also the demo's own invented bakery or ordinary words in the product's wordlists
    skip = {"Crumb & Co", "Studio", "Systems", "Labs"}
    names = {n for n in names if n not in skip and len(n) >= 5}
    assert len(names) >= 40, len(names)
    for p in _guarded_files():
        text = _flat(p)
        for n in names:
            key = ascii_letters(n).lower()
            assert key not in text, (p.name, n)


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


def test_the_scopes_toml_on_the_reviewers_export_has_single_name_keywords():
    sys.path.insert(0, str(Path(__file__).parent))
    import tempfile

    from realistic import evalset

    script, _, cc = evalset.SETS["rev10"]
    with tempfile.TemporaryDirectory() as d:
        convs = evalset.make(script, Path(d) / "x", cc)
    lit = evalset.literal_config(convs)
    assert lit["scopes"]["kjaerholm"]["keywords"] == ["Kjærholm"]
    assert not any("Supper" in k for v in lit["scopes"].values() for k in v["keywords"])


def test_a_keyword_of_ordinary_words_alone_is_generic():
    from tonebank.scopes import _generic

    assert _generic("Supper Club") and _generic("Cake Shop") and _generic("Coffee Roasters")
    assert not _generic("Kjærholm Signs") and not _generic("Rêverie") and not _generic("Magpie")
