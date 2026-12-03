"""Regression tests for independent review round 8 (scopes, promotion safety, dictation, phrasings).

Each test fails on the round-7 code (1d6c1cc).
"""

import re
from pathlib import Path

from test_round7 import chat, conf, found

from tonebank import classify, cluster
from tonebank.config import Config, parse_config
from tonebank.harvest import harvest
from tonebank.models import Conversation, Occurrence, Turn
from tonebank.scopes import suggest_scopes

ROOT = Path(__file__).resolve().parents[1]
LONG = "Our hassle free service is top-notch, seamless. artisanal bread, hand-made, magical." + " word" * 100


def _convs(rows):
    return [
        Conversation(f"c{i}", t, None, [Turn("human", x), Turn("assistant", "Ok.")], "claude.ai")
        for i, (t, x) in enumerate(rows)
    ]


FILLER = [(f"Misc {i}", "Explain compound interest simply.") for i in range(8)]


# -------------------------------------------------------------- scopes


def test_names_that_share_chats_become_one_scope_with_both_as_keywords():
    rows = []
    for i in range(4):  # a product and its company named in different messages of the same chats
        rows.append(
            Conversation(
                f"c{i}",
                f"Launch plan {i}",
                None,
                [
                    Turn("human", "Draft the Tallyfox release note."),
                    Turn("assistant", "Ok."),
                    Turn("human", "Now a hiring post for the Bramble Labs team."),
                    Turn("assistant", "Ok."),
                ],
                "claude.ai",
            )
        )
    got = suggest_scopes(rows + _convs(FILLER), Config())
    assert len(got) == 1 and set(got[0].keywords) == {"Bramble Labs", "Tallyfox"}


def test_two_names_that_never_share_a_chat_stay_two_scopes():
    rows = (
        [(f"Tallyfox note {i}", "Write a note for Tallyfox users.") for i in range(3)]
        + [(f"Bramble Labs post {i}", "Write a post for the Bramble Labs team.") for i in range(3)]
        + FILLER
    )
    assert len(suggest_scopes(_convs(rows), Config())) == 2


def test_accented_names_are_one_scope_with_an_unaccented_alias():
    rows = (
        [(f"Železný Pottery order {i}", "Write to the Železný Pottery customers.") for i in range(3)]
        + [(f"Zelezny Pottery reply {i}", "Reply to a Zelezny Pottery customer.") for i in range(2)]
        + FILLER
    )
    got = suggest_scopes(_convs(rows), Config())
    assert len(got) == 1 and "Zelezny Pottery" in got[0].keywords and "Železný Pottery" in got[0].keywords
    cfg = parse_config({"scopes": {"zelezny": {"keywords": ["Železný Pottery"]}}})
    conv = _convs([("Order", "Write to a Zelezny Pottery customer.")])[0]
    assert classify.assign_scope(conv, cfg) == "zelezny"


def test_an_invented_name_typed_in_lower_case_still_matches_and_is_not_proper_noun():
    rows = (
        [(f"Fernwick post {i}", "Write a post for Fernwick Studio.") for i in range(3)]
        + [("fernwick caption", "write a caption for fernwick studio")]
        + FILLER
    )
    got = suggest_scopes(_convs(rows), Config())
    assert len(got) == 1 and got[0].proper_noun is False
    cfg = parse_config({"scopes": {"fernwick": {"keywords": ["Fernwick Studio"]}}})
    assert classify.assign_scope(_convs(rows)[3], cfg) == "fernwick"


def test_a_rule_fragment_is_never_suggested_as_a_business():
    rows = [(f"Edit {i}", "Use British spelling please. Write a note for the shop.") for i in range(5)] + FILLER
    assert [s.name for s in suggest_scopes(_convs(rows), Config())] == []


# -------------------------------------------------------------- promotion


def _occ(text, scope, i):
    return Occurrence(text, f"{scope}{i}", "t", "2026-01-01", scope, "email", 5, ["no"], None, True, False, False)


def test_scopes_that_co_occur_do_not_promote_a_rule():
    occs = [_occ("Never use 'seamless'.", "a", 1), _occ("Never use 'seamless'.", "b", 2)]
    assert [c.scope for c in cluster.cluster_all(occs, "everywhere", 0.5)] == ["everywhere"]
    linked = [frozenset({"a", "b"})]
    got = cluster.cluster_all(occs, "everywhere", 0.5, linked=linked)
    assert sorted(c.scope for c in got) == ["a", "b"]


def test_linked_scopes_come_from_shared_chats():
    from tonebank.harvest import linked_scopes

    pairs = linked_scopes([{"a", "b"}, {"a", "b"}, {"a"}, {"c"}])
    assert frozenset({"a", "b"}) in pairs and not any("c" in p for p in pairs)


def test_a_vague_too_long_is_not_promoted_over_disagreeing_word_limits():
    occs = [
        _occ("Avoid being too long.", "a", 1),
        _occ("Avoid being too long.", "b", 2),
        _occ("Keep it under 80 words.", "c", 3),
        _occ("Keep it under 120 words.", "d", 4),
    ]
    got = cluster.cluster_all(occs, "everywhere", 0.5)
    assert "everywhere" not in {c.scope for c in got if c.text.startswith("Avoid being")}


# -------------------------------------------------------------- dictation


def test_dictated_punctuation_is_undone_inside_values():
    got = found("never say hassle free period sign off with talk soon comma the Corvo crew period", LONG)
    assert "Never use 'hassle free'." in got
    assert "Sign off with 'Talk soon, the Corvo crew'." in got


def test_the_phrase_and_the_word_extract_the_whole_value():
    assert "Never use 'top notch'." in found("do not use the phrase top notch", LONG) or (
        "Never use 'top-notch'." in found("do not use the phrase top notch", LONG)
    )
    assert "Never use 'magical'." in found("please dont use the word magical", LONG)


# -------------------------------------------------------------- phrasings


def test_l1_phrasings():
    assert "Open with 'Hey there'." in found("open w/ Hey there.", LONG)
    assert "Open with 'Dear friends'." in found("start always Dear friends.", LONG)
    assert "Use at most 4 hashtags." in found("not more than four hashtags please", LONG)
    assert "Never use 'artisanal'." in found("artisanal is not good word, dont use.", LONG)
    assert "Sign off with 'Warmly, Studio'." in found("signoff shoud be Warmly, Studio", LONG)
    assert "Use British spelling." in found("english spelling please, not american", LONG)


def test_a_bare_dont_use_is_not_a_rule():
    assert not any(r.lower().startswith("dont use") for r in found("artisanal is not good word, dont use.", LONG))


def test_l2_a_reason_after_the_comma_is_not_part_of_the_phrase():
    got = found("dont say magical, every photographer on earth says magical", LONG)
    assert got == ["Never use 'magical'."]


def test_l2_the_same_ban_in_two_task_types_is_one_candidate_seen_twice():
    convs = [
        chat(0, "dont say seamless, every shop says seamless", first="Write an email about the sale."),
        chat(1, "never use the word seamless", first="Write a social media post about the sale."),
    ]
    res = harvest(convs, Config(), None, None, 1)
    ban = [c for c in res.candidates if "seamless" in c.text]
    assert len(ban) == 1 and ban[0].seen == 2


def test_l3_from_now_on_always_in_the_first_message_is_a_standing_rule():
    first = "Write the about page. From now on always write as we, not I."
    got = conf(["Make it warmer."], first=first)
    assert any(v[0] == "high" for k, v in got.items() if "we" in k.lower()), got


def test_l4_a_standing_list_rule_applies_to_every_task():
    first = "My rules:\n- never use the word seamless\n- no exclamation marks\nWrite an email about the sale."
    res = harvest([chat(0, "ok", first=first)], Config(), None, None, 1)
    assert {c.task for c in res.candidates if "seamless" in c.text} == {"general"}


# -------------------------------------------------------------- examples and docs


def test_assistant_preambles_are_not_part_of_the_example_text():
    from tonebank.parsers import _clean_turns

    turns = [
        Turn("human", "Write a note."),
        Turn("assistant", "Let me check the folder."),
        Turn("assistant", "Dear all, we are open."),
    ]
    out = _clean_turns(turns, True)
    assert [t.text for t in out if t.role == "assistant"] == ["Dear all, we are open."]


def test_no_review_data_names_in_the_source():
    """Every business keyword in a truth file, and every reviewer's probe name, is absent from source and docs."""
    import json

    from tonebank.textfold import ascii_letters

    names = {"Marlow", "Zentrova", "Mossy", "Henderson", "Henley", "Ashgrove", "Nimbus", "Tarnwick", "Wrenfield"}
    for f in (ROOT / "tests" / "realistic").glob("*_truth.json"):
        for sc in json.loads(f.read_text(encoding="utf-8"))["config"]["scopes"].values():
            names |= {k for k in sc["keywords"] if len(k) >= 5 and k[0].isupper()}
    names -= {"Wren Joinery"}  # a two-word name; its first word is an ordinary word
    files = [p for p in (ROOT / "src").rglob("*.py") if p.name != "wordlists.py"]  # general English words live there
    files += [ROOT / "README.md", ROOT / "CHANGELOG.md"]
    for p in files:
        text = ascii_letters(p.read_text(encoding="utf-8")).lower()
        for n in names:
            assert ascii_letters(n).lower() not in text, (p.name, n)


def test_the_changelog_has_no_round_numbers_in_its_released_line():
    text = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
    assert not re.search(r"\bround \d", text, re.I)
