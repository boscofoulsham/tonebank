"""Regression tests for independent review round 9 (letters that do not decompose, pre-ticked recall, counts).

Each test fails on the round-8 code (02991d6).
"""

from pathlib import Path

import pytest

from tonebank import classify
from tonebank.config import Config, parse_config, slug
from tonebank.models import Conversation, Turn
from tonebank.scopes import suggest_scopes

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
D = (
    "Hi {{first_name}},\n\nHello honey lovers! Just checking in. Our liquid gold is no job too big, a timeless treat! "
    "Isn't it great? Best regards, Nell. Thanks so much for your custom and we hope this email finds you well."
)


# -------------------------------------------------------------- H1: letters that NFKD leaves alone


def _latin_letters():
    for cp in [*range(0xC0, 0x100), *range(0x100, 0x180)]:
        if cp not in (0xD7, 0xF7):
            yield chr(cp)


def test_every_latin_1_and_extended_a_letter_folds_to_ascii():
    from tonebank.textfold import ascii_letters

    bad = [c for c in _latin_letters() if not ascii_letters(c).isascii() or not ascii_letters(c)]
    assert bad == []
    assert ascii_letters("Søndergård Łódź Ærø ß đ œ þ ı") == "Sondergard Lodz AEro ss d oe th i"


def test_every_latin_letter_makes_a_slug_with_no_dropped_letters():
    assert slug("Søndergård Tailoring") == "sondergard-tailoring"
    assert slug("Łukasz") == "lukasz" and slug("Søren") == "soren" and slug("Ærøskøbing") == "aeroskobing"
    for c in _latin_letters():
        assert slug("a" + c + "b") != "ab" or c in "­", c  # no letter is silently dropped


@pytest.mark.parametrize("typed", ["Sondergard", "Søndergard", "Sondergård", "søndergård", "SØNDERGÅRD"])
def test_a_keyword_with_o_slash_matches_every_way_of_typing_it(typed):
    cfg = parse_config({"scopes": {"sondergard": {"keywords": ["Søndergård"]}}})
    conv = Conversation(
        "c",
        "Hello",
        None,
        [Turn("human", f"Write a note for {typed} Tailoring."), Turn("assistant", "Ok")],
        "claude.ai",
    )
    assert classify.assign_scope(conv, cfg) == "sondergard"


def test_an_l_stroke_keyword_matches_the_plain_form_and_the_reverse():
    cfg = parse_config({"scopes": {"lodz": {"keywords": ["Łódź Bakes"]}, "zelezny": {"keywords": ["Zelezny"]}}})
    for text, want in (("Lodz Bakes menu", "lodz"), ("Łodz Bakes menu", "lodz"), ("Železný order", "zelezny")):
        conv = Conversation("c", "t", None, [Turn("human", text), Turn("assistant", "Ok")], "claude.ai")
        assert classify.assign_scope(conv, cfg) == want


def test_scopes_suggests_the_unaccented_alias_of_an_o_slash_name_and_a_clean_slug():
    rows = [(f"Søndergård Tailoring order {i}", "Write to the Søndergård Tailoring customers.") for i in range(3)]
    rows += [(f"Sondergard Tailoring reply {i}", "Reply to a Sondergard Tailoring customer.") for i in range(2)]
    rows += [(f"Misc {i}", "Explain compound interest simply.") for i in range(8)]
    convs = [
        Conversation(f"c{i}", t, None, [Turn("human", x), Turn("assistant", "Ok.")], "claude.ai")
        for i, (t, x) in enumerate(rows)
    ]
    got = suggest_scopes(convs, Config())
    assert len(got) == 1 and got[0].name == "sondergard"
    assert {"Søndergård", "Sondergard"} <= set(got[0].keywords)


def test_the_readme_claim_about_accents_is_true_for_o_slash_and_l_stroke():
    assert "ø" in README and "ł" in README


# -------------------------------------------------------------- M1: phrasings


# -------------------------------------------------------------- scopes: places and cafe names


def test_counties_and_planets_are_not_offered_as_businesses(monkeypatch):
    from tonebank import scopes

    monkeypatch.setattr(scopes, "PLACES", scopes.PLACES | {"marrowshire"})  # an invented county in the place list
    rows = [(f"Hive {i}", "Our hives are in Marrowshire, the best honey on Earth.") for i in range(6)] + [
        (f"Misc {i}", "Explain compound interest simply.") for i in range(8)
    ]
    convs = [
        Conversation(f"c{i}", t, None, [Turn("human", x), Turn("assistant", "Ok.")], "claude.ai")
        for i, (t, x) in enumerate(rows)
    ]
    assert suggest_scopes(convs, Config()) == []


def test_a_name_with_a_leading_cafe_is_found():
    rows = [(f"Café Zola menu {i}", "Write the menu blurb for Café Zola, our cafe.") for i in range(4)]
    rows += [(f"Misc {i}", "Explain compound interest simply.") for i in range(8)]
    convs = [
        Conversation(f"c{i}", t, None, [Turn("human", x), Turn("assistant", "Ok.")], "claude.ai")
        for i, (t, x) in enumerate(rows)
    ]
    got = suggest_scopes(convs, Config())
    assert len(got) == 1 and "Café Zola" in got[0].keywords


# -------------------------------------------------------------- examples, changelog, timing


def test_the_changelog_does_not_state_the_old_recall_target():
    assert "70% pre-ticked" not in (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")


def test_linking_only_looks_at_chats_that_name_both_names(monkeypatch):
    """The product-and-company check reads chats that name both, not every chat for every pair of names."""
    from tonebank import scopes

    calls = []
    real = scopes._owned_by

    def spy(product, company, texts):
        calls.append(len(texts))
        return real(product, company, texts)

    monkeypatch.setattr(scopes, "_owned_by", spy)
    rows = [(f"Acorn {i}", "Write for Acorn Pottery.") for i in range(5)] + [
        (f"Birch {i}", "Write for Birch Bikes.") for i in range(5)
    ]
    rows += [(f"Misc {i}", "Explain compound interest simply.") for i in range(30)]
    convs = [
        Conversation(f"c{i}", t, None, [Turn("human", x), Turn("assistant", "Ok.")], "claude.ai")
        for i, (t, x) in enumerate(rows)
    ]
    suggest_scopes(convs, Config())
    assert all(n <= 5 for n in calls)
