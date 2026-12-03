"""Regression tests for independent review round 9 (letters that do not decompose, pre-ticked recall, counts).

Each test fails on the round-8 code (dc4777f).
"""

import json
import re
import sys
import zipfile
from pathlib import Path

import pytest
from test_round1 import cli
from test_round7 import chat, found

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
    assert len(got) == 1 and got[0].name == "sondergard-tailoring"
    assert {"Søndergård Tailoring", "Sondergard Tailoring"} <= set(got[0].keywords)


def test_the_readme_claim_about_accents_is_true_for_o_slash_and_l_stroke():
    assert "ø" in README and "ł" in README


# -------------------------------------------------------------- M1: phrasings


def test_a_trailing_justification_is_not_part_of_the_value():
    assert found("Open with Hi {{first_name}}, same as always.", D) == ["Open with 'Hi {{first_name}}'."]
    assert found("open with Hello honey lovers like the newsletter", D) == ["Open with 'Hello honey lovers'."]
    assert found("Sign off With thanks, Mads like I always do.", D) == ["Sign off with 'With thanks, Mads'."]


def test_a_formality_correction_with_a_reason_is_the_plain_rule():
    assert found("Less formal please its a thank you not a complaint.", D) == ["Make it less formal."]
    assert found("Avoid being too formal, its a newsletter for honey people not a letter from the bank.", D) == [
        "Avoid being too formal."
    ]
    assert found("this needs to be more formal comma it is a quote period", D) == ["Make it more formal."]


@pytest.mark.parametrize(
    "said,rule",
    [
        ("stop calling it liquid gold", "Never use 'liquid gold'."),
        ("never say just checking in", "Never use 'just checking in'."),
        ("dont say just checking in", "Never use 'just checking in'."),
        ("dont use no job too big", "Never use 'no job too big'."),
        ("only one ! please", "Use at most 1 exclamation mark."),
        ("one ! max", "Use at most 1 exclamation mark."),
        ("good morning as the greeting please", "Open with 'Good morning'."),
        ("It's just me, so use I not we.", "Write in the first person singular ('I', not 'we')."),
        ("please no long dash — em dash", "No em dashes."),
        ("cheers, the Pellwick team as the signoff please", "Sign off with 'Cheers, the Pellwick team'."),
        ("start with Evening all", "Open with 'Evening all'."),
    ],
)
def test_more_phrasings(said, rule):
    assert found(said, D) == [rule]


def test_a_dictated_run_on_keeps_the_rule_after_an_unread_clause():
    got = found("dont say just checking in period this needs to be more formal comma it is a quote period", D)
    assert got == ["Never use 'just checking in'.", "Make it more formal."]


def test_imperative_mood_in_a_comma_list():
    draft = "Here is a commit message:\n\nRefactored the reminder scheduler"
    got = found("commit subject under 50 chars, imperative mood, no emojis.", draft)
    assert "Use the imperative mood in commit subjects." in got and "No emojis." in got


def test_an_opener_ban_and_a_plain_ban_of_one_phrase_are_the_same_rule_and_promote():
    from tonebank.harvest import harvest

    cfg = parse_config(
        {"scopes": {"a": {"keywords": ["Acorn"]}, "b": {"keywords": ["Birch"]}, "c": {"keywords": ["Cedar"]}}}
    )
    d = "Hi, just checking in. Thanks"
    fixes = [
        ("Acorn", "dont start with just checking in"),
        ("Acorn", "dont say just checking in"),
        ("Birch", "Never 'just checking in'."),
        ("Birch", "never say just checking in"),
        ("Cedar", "dont open with just checking in"),
    ]
    convs = []
    for i, (biz, fix) in enumerate(fixes):
        convs.append(
            Conversation(
                f"c{i}",
                f"{biz} email {i}",
                None,
                [
                    Turn("human", f"Write an email for {biz}."),
                    Turn("assistant", d),
                    Turn("human", fix),
                    Turn("assistant", "Done."),
                ],
                "claude.ai",
            )
        )
    res = harvest(convs, cfg, None, None, 1)
    shared = [c for c in res.candidates if "just checking in" in c.text]
    assert [c.scope for c in shared] == ["everywhere"] and shared[0].text == "Never use 'just checking in'."


def test_a_lower_case_signoff_takes_the_casing_of_the_draft():
    draft = "Dear customer,\n\nYour move is booked.\n\nKind regards,\nAcme Removals"
    got = found("sign off with kind regards comma acme removals period", draft)
    assert got == ["Sign off with 'Kind regards, Acme Removals'."]


def test_no_rhetorical_questions_is_a_style_rule_not_a_phrase_ban():
    assert found("no rhetorical questions", "Isn't it great? Who wouldn't want that?") == [
        "Do not use rhetorical questions."
    ]
    from tonebank.rulekinds import structured_rules

    got = structured_rules("Do not use rhetorical questions.")
    assert [r.kind for r in got] == ["format"]  # so build does not pool it into a list of banned words


# -------------------------------------------------------------- scopes: places and cafe names


def test_counties_and_planets_are_not_offered_as_businesses():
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


# -------------------------------------------------------------- M2: the count is the ticked boxes


def _export(tmp_path, convs):
    d = tmp_path / "exp"
    d.mkdir()
    msgs = []
    for c in convs:
        msgs.append(
            {
                "uuid": c.id,
                "name": c.title,
                "created_at": "2026-03-01T10:00:00.000000Z",
                "updated_at": "2026-03-01T10:00:00.000000Z",
                "chat_messages": [
                    {
                        "uuid": f"{c.id}-{i}",
                        "sender": t.role,
                        "text": t.text,
                        "content": [{"type": "text", "text": t.text}],
                        "created_at": f"2026-03-01T10:0{i}:00.000000Z",
                    }
                    for i, t in enumerate(c.turns)
                ],
            }
        )
    with zipfile.ZipFile(d / "e.zip", "w") as z:
        z.writestr("conversations.json", json.dumps(msgs))
    return d / "e.zip"


def test_the_pre_ticked_count_is_the_number_of_ticked_boxes(tmp_path):
    draft = "Dear all, just checking in. We are delighted. Best, Sam"
    convs = []
    for i in range(3):  # a business that is configured
        convs.append(
            chat(
                i,
                "never use 'just checking in'",
                first="Write an email for Acorn Pottery.",
                draft=draft,
                title=f"Acorn {i}",
            )
        )
    for i in range(3, 6):  # chats that name no business state a repeated rule too
        convs.append(
            chat(i, "no exclamation marks", first="Write a note about the weather.", draft=draft, title=f"Misc {i}")
        )
    zip_path = _export(tmp_path, convs)
    (tmp_path / "tonebank.toml").write_text('[scopes.acorn]\nkeywords = ["Acorn"]\n', encoding="utf-8")
    r = cli("harvest", str(zip_path), "--config", str(tmp_path / "tonebank.toml"), cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    text = (tmp_path / "tonebank" / "candidates.md").read_text(encoding="utf-8")
    ticked = len(re.findall(r"^- \[x\]", text, re.M))
    m = re.search(r"(\d+) high-confidence rules? pre-ticked; (\d+) to review", r.stdout)
    assert (
        m
        and int(m.group(1)) == ticked
        and int(m.group(1)) + int(m.group(2)) == len(re.findall(r"^- \[[ x]\]", text, re.M))
    )
    assert re.search(r"\d+ repeated rules? (?:are|is) in the unscoped section", r.stdout)


# -------------------------------------------------------------- examples, changelog, timing


def test_an_example_that_breaks_a_shared_rule_is_dropped():
    from tonebank.build import Rule, _drop_contradicting_examples

    shared = Rule("Do not use rhetorical questions.", 3, [], "format", "style:rhetorical questions")
    mine = Rule(
        "Open with 'Good morning'.",
        2,
        [("a", "Good morning, Getting married?"), ("b", "Good morning.")],
        "greeting",
        "greeting",
    )
    out = {("everywhere", "general"): [shared], ("tailor", "email"): [mine]}
    _drop_contradicting_examples(out, "everywhere")
    assert mine.examples == [("b", "Good morning.")]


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


# -------------------------------------------------------------- the reviewer's export


@pytest.mark.parametrize("literal", [False, True])
def test_rev9_meets_the_targets(literal):
    sys.path.insert(0, str(ROOT / "tests" / "realistic"))
    import evalset

    r = evalset.measure("rev9", literal=literal)
    assert r["pre"]["precision"] >= 0.95, r["pre"]["wrong"]
    assert r["pre"]["recall"] >= 0.50, r["pre"]["missed"]
    assert r["all"]["recall"] >= 0.85, r["all"]["missed"]
