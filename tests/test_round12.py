"""Regression tests for independent review round 12 (recency, ban against request, closing lines, scope keywords).

Each test fails on the round-11 code (46acce2).
"""

import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

import pytest
from test_round1 import item

from tonebank import build as B
from tonebank import candidates as cand
from tonebank import classify, rulekinds, textfold
from tonebank.config import Config
from tonebank.harvest import harvest
from tonebank.models import Conversation, Turn
from tonebank.scopes import suggest_scopes

try:  # absent on the code before review 12: the tests that use them then fail one by one, not at collection
    from tonebank.cli import _resolved_items
except ImportError:  # pragma: no cover
    _resolved_items = None
try:
    from tonebank.detect import fix_typos
except ImportError:  # pragma: no cover
    fix_typos = None
from tonebank.detect import self_correct

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
DRAFT = "Dear customer, we regret the delay to the delivery of your order."


def _chat(i, day, fix, title="Note", draft=DRAFT, final="Here is a rewrite."):
    turns = [Turn("human", "Write a note."), Turn("assistant", draft), Turn("human", fix), Turn("assistant", final)]
    return Conversation(f"c{i}", title, datetime.fromisoformat(f"{day}T10:00:00"), turns, "claude.ai")


def _items(chats):
    return _resolved_items(harvest(chats, Config(), None, None, 1))


def _ticked(items):
    return sorted(i.text for i in items if i.checked)


# ------------------------------------------------------------------ recency: the newer of two contradicting rules wins


def test_a_clearly_newer_value_is_ticked_and_the_older_one_is_superseded_whatever_the_counts():
    chats = [
        _chat(1, "2026-01-05", "Use American spelling."),
        _chat(2, "2026-01-12", "Use American spelling."),
        _chat(3, "2026-02-02", "Use American spelling."),
        _chat(4, "2026-09-09", "Use British spelling from now on."),
    ]
    items, conflicts, superseded = _items(chats)
    assert _ticked(items) == ["Use British spelling."]
    old = next(i for i in items if i.text == "Use American spelling.")
    assert not old.checked and old.superseded.startswith("on 2026-09-09 by")
    assert not conflicts and len(superseded) == 1 and "2026-01-05 to 2026-02-02" in superseded[0]


def test_interleaved_values_are_held_with_dates_and_the_newer_side_marked():
    chats = [
        _chat(1, "2026-01-05", "Use at most 4 hashtags."),
        _chat(2, "2026-02-05", "Use at most 2 hashtags."),
        _chat(3, "2026-03-05", "Use at most 4 hashtags."),
        _chat(4, "2026-04-05", "Use at most 2 hashtags."),
    ]
    items, conflicts, superseded = _items(chats)
    assert _ticked(items) == [] and not superseded
    assert len(conflicts) == 1 and "NEWER" in conflicts[0] and "2026-02-05 to 2026-04-05" in conflicts[0]
    assert all(i.held for i in items if "hashtags" in i.text)


def test_the_newer_rule_is_ticked_when_it_was_stated_as_a_change_and_the_old_one_is_never_ticked():
    chats = [
        _chat(1, "2026-02-01", "Use at most 5 hashtags."),
        _chat(2, "2026-02-10", "Use at most 5 hashtags."),
        _chat(3, "2026-09-23", "Use at most 3 hashtags from now on."),
    ]
    items, _, _ = _items(chats)
    assert _ticked(items) == ["Use at most 3 hashtags."]
    assert [i for i in items if i.text == "Use at most 3 hashtags."][0].replaces


def test_candidates_md_carries_dates_and_the_superseded_marker_and_reads_back():
    chats = [
        _chat(1, "2026-01-05", "Use American spelling."),
        _chat(2, "2026-09-09", "Use British spelling from now on."),
    ]
    res = harvest(chats, Config(), None, None, 1)
    items, conflicts, superseded = _resolved_items(res)
    text = cand.render(items, res.stats(), ["everywhere"], conflicts, superseded)
    assert "## Superseded by newer rules" in text and "  - dates: 2026-01-05" in text
    back, _ = cand.parse(text)
    old = next(i for i in back if i.text == "Use American spelling.")
    assert old.superseded and old.first == old.last == "2026-01-05" and not old.checked


def test_both_sides_ticked_with_a_clear_order_keep_the_newer_and_say_so(tmp_path):
    old = item("everywhere", "general", "Use American spelling.", seen=3)
    new = item("everywhere", "general", "Use British spelling.", seen=1)
    new.standing = True
    old.first, old.last, new.first, new.last = "2026-01-01", "2026-02-01", "2026-09-01", "2026-09-01"
    rep = B.build([old, new], Config(), tmp_path / "o", tmp_path / "o" / "skills", today="2026-12-04")
    body = (tmp_path / "o" / "skills" / "everywhere-style" / "SKILL.md").read_text()
    assert "British" in body and "American" not in body and not rep.disputes
    assert any("replaced by the newer" in n for n in rep.notes) and rep.left_out == ["Use American spelling."]


def test_both_sides_ticked_with_no_order_are_left_out_and_listed_with_dates(tmp_path):
    a = item("everywhere", "general", "Use American spelling.", seen=2)
    b = item("everywhere", "general", "Use British spelling.", seen=2)
    a.first, a.last, b.first, b.last = "2026-01-01", "2026-05-01", "2026-03-01", "2026-09-01"
    rep = B.build([a, b], Config(), tmp_path / "o", tmp_path / "o" / "skills", today="2026-12-04")
    assert len(rep.disputes) == 1 and "NEWER" in rep.disputes[0] and "2026-03-01 to 2026-09-01" in rep.disputes[0]


# ------------------------------------------------------------------ H3: a ban against a request, in one skill


def test_harvest_holds_a_ban_and_a_request_for_the_same_word_with_no_clear_order():
    chats = [
        _chat(1, "2026-01-05", "Never use 'ritual'.", draft="Our ritual tasting."),
        _chat(2, "2026-02-05", "Never use 'ritual'.", draft="Our ritual tasting."),
        _chat(3, "2026-01-20", "Use 'ritual' in every caption."),
        _chat(4, "2026-03-20", "Use 'ritual' in every caption."),
    ]
    items, conflicts, _ = _items(chats)
    assert not [t for t in _ticked(items) if "ritual" in t]
    assert conflicts and "ritual" in conflicts[0]


def test_a_newer_request_replaces_an_older_ban_and_an_older_request_gives_way_to_a_newer_ban():
    chats = [
        _chat(1, "2026-01-05", "Never use 'artisan'.", draft="Our artisan loaf."),
        _chat(2, "2026-01-12", "Never use 'artisan'.", draft="Our artisan loaf."),
        _chat(3, "2026-06-01", "Use 'artisan' in every caption."),
        _chat(4, "2026-06-10", "Use 'artisan' in every caption."),
    ]
    items, _, superseded = _items(chats)
    assert _ticked(items) == ["Use 'artisan' in every caption."] and superseded
    chats = [
        chats[2],
        chats[3],
        _chat(5, "2026-08-01", "Never use 'artisan'.", draft="Our artisan loaf."),
        _chat(6, "2026-08-09", "Never use 'artisan'.", draft="Our artisan loaf."),
    ]
    items, _, _ = _items(chats)
    assert _ticked(items) == ["Never use 'artisan'."]


def test_a_single_stray_newer_chat_does_not_overturn_a_repeated_ban_but_holds_it():
    chats = [
        _chat(1, "2026-01-05", "Never use 'artisan'.", draft="Our artisan loaf."),
        _chat(2, "2026-01-12", "Never use 'artisan'.", draft="Our artisan loaf."),
        _chat(3, "2026-06-01", "Use 'artisan' in every caption."),
    ]
    items, conflicts, _ = _items(chats)
    assert not _ticked(items) and conflicts and "NEWER" in conflicts[0]


def test_build_never_ships_a_skill_that_bans_and_asks_for_the_same_word(tmp_path):
    items = [
        item("everywhere", "general", "Never use 'ritual'.", seen=3),
        item("everywhere", "email", "Never use 'ritual'.", seen=2),
        item("everywhere", "general", "Never use 'heritage'.", seen=2),
        item("everywhere", "email", "Instead of 'handmade', write 'heritage'.", seen=2),
        item("everywhere", "email", "Use 'ritual'.", seen=2),
        item("everywhere", "email", "Keep it under 90 words.", seen=2),
    ]
    rep = B.build(items, Config(), tmp_path / "o", tmp_path / "o" / "skills", today="2026-12-04")
    body = (tmp_path / "o" / "skills" / "everywhere-style" / "SKILL.md").read_text()
    assert (
        "Never use 'ritual'" not in body and "Use 'ritual'" not in body and "heritage" not in body.split("## Source")[0]
    )
    assert len(rep.disputes) == 2 and not rep.clashes


def test_a_nobody_says_remark_is_not_a_request_for_the_word():
    from tonebank.termclash import term_use

    assert term_use("Nobody says 'obsessed' like that.") == (("obsessed",), ())


# ------------------------------------------------------------------ H2: examples never carry a closing line


@pytest.mark.parametrize(
    "draft, kept",
    [
        ("Hi,\n\nWe open at nine.\n\nStay sweet, Tove", "Hi,\n\nWe open at nine."),
        ("Hi,\n\nWe open at nine.\n\nThe Plinthly team", "Hi,\n\nWe open at nine."),
        ("Dear Mr Berg,\n\nWe open at nine.\n\nKind regards,\nDušan Đorđević", "Dear Mr Berg,\n\nWe open at nine."),
        ("Hi,\n\nWe open at nine.\n\nNamaste, Zoé", "Hi,\n\nWe open at nine."),
        ("Hi,\n\nWe open at nine.\n\nOnwards,\nRhoswen", "Hi,\n\nWe open at nine."),
        ("Hi,\n\nWe open at nine.\n\nBest,\nthe Çelik team", "Hi,\n\nWe open at nine."),
        ("Hi,\n\nThanks for asking.", "Hi,\n\nThanks for asking."),
        ("Hi,\n\nBook on the site.", "Hi,\n\nBook on the site."),
    ],
)
def test_closing_lines_are_stripped_by_shape_in_any_script(draft, kept):
    assert rulekinds.strip_signoff(draft) == kept


def test_collapsed_text_that_ends_with_a_valediction_and_name_is_recognised():
    assert rulekinds.ends_with_closing("We open at nine. See you soon. Stay sweet, Tove")
    assert rulekinds.ends_with_closing("We open soon. The Plinthly team")
    assert not rulekinds.ends_with_closing("We make cider, beer and wine")


def test_examples_in_a_no_scope_skill_leave_out_any_draft_that_holds_a_sign_off_value(tmp_path):
    ex = [cand.Pair("Hello, old text here. Stay sweet, Tove", "Hello, new text here. Stay sweet, Tove")]
    keep = [cand.Pair("Hello, old text here.", "Hello, new text here.")]
    items = [
        item("everywhere", "email", "Sign off with 'Stay sweet, Tove'.", seen=2),
        item("everywhere", "email", "Keep it under 50 words.", seen=2),
    ]
    items[1].examples = ex + keep
    B.build(items, Config(), tmp_path / "o", tmp_path / "o" / "skills", today="2026-12-04")
    body = (tmp_path / "o" / "skills" / "everywhere-style" / "SKILL.md").read_text()
    assert "Stay sweet, Tove" in body.split("## Instead of")[0] and "new text here." in body
    assert body.count("Stay sweet") == 1


# ------------------------------------------------------------------ H1: scope keywords


def _name_chats(k_full, k_bare, others=8, name="Quillfeather", noun="Signs"):
    chats = []
    for i in range(k_full):
        chats.append(
            _chat(
                i,
                f"2026-01-{i + 1:02d}",
                "Less formal please.",
                f"{name} {noun} flyer",
                draft=f"{name} {noun} makes signs.",
                first=None,
            )
            if False
            else Conversation(
                f"f{i}",
                f"{name} {noun} flyer",
                None,
                [
                    Turn("human", f"Write a flyer for {name} {noun}."),
                    Turn("assistant", "Dear all."),
                    Turn("human", "Less formal please."),
                    Turn("assistant", "Hi all."),
                ],
                "claude.ai",
            )
        )
    for i in range(k_bare):
        chats.append(
            Conversation(
                f"b{i}",
                f"{name.lower()} reply {i}",
                None,
                [
                    Turn("human", f"reply for {name.lower()}, my sign shop"),
                    Turn("assistant", "Dear all."),
                    Turn("human", "Less formal please."),
                    Turn("assistant", "Hi all."),
                ],
                "claude.ai",
            )
        )
    topics = ["tomatoes", "pensions", "kayaks", "tides", "violins", "mortgages", "ferrets", "kilns"]
    for i in range(others):
        chats.append(
            Conversation(
                f"o{i}",
                f"About {topics[i % 8]}",
                None,
                [
                    Turn("human", f"Tell me about {topics[i % 8]}."),
                    Turn("assistant", "Sure."),
                    Turn("human", "thanks"),
                    Turn("assistant", "Welcome."),
                ],
                "claude.ai",
            )
        )
    return chats


def test_a_name_followed_by_a_descriptor_is_shortened_even_when_the_bare_name_is_used_in_three_chats():
    found = suggest_scopes(_name_chats(4, 3), Config())
    assert [s.keywords for s in found] == [["Quillfeather"]]
    assert found[0].conversations >= 7


def test_the_shortening_still_applies_with_one_bare_chat():
    assert [s.keywords for s in suggest_scopes(_name_chats(4, 1), Config())] == [["Quillfeather"]]


@pytest.mark.parametrize(
    "keyword, text",
    [
        ("Đorđević", "email for Djordjevic Joinery"),
        ("Đorđević", "email for dordevic joinery"),
        ("Đorđević", "email for ĐORĐEVIĆ joinery"),
        ("Müller", "reply to Mueller and Sons"),
        ("Müller", "reply to Muller and Sons"),
        ("Gjørup", "note for Gjoerup Ironworks"),
        ("Gjørup", "note for Gjorup Ironworks"),
        ("Čapek", "note for Chapek Tours"),
        ("Ääni", "note for Aeaeni Labs"),
    ],
)
def test_common_alternative_transliterations_match_the_keyword(keyword, text):
    assert classify.keyword_hits(keyword, text, "") >= 1


def test_spellings_lists_the_plain_form_first_and_each_alternative_once():
    assert textfold.spellings("Đorđević") == ["Dordevic", "Djordjevic"]
    assert textfold.spellings("Plain") == ["Plain"]
    assert textfold.spellings("Müller") == ["Muller", "Mueller"]


def test_weekday_and_month_names_are_not_offered_as_businesses():
    chats = []
    for i in range(8):
        chats.append(
            Conversation(
                f"s{i}",
                f"Saturdays post {i}",
                None,
                [
                    Turn("human", f"Post for Saturdays, number {i}."),
                    Turn("assistant", "Ok."),
                    Turn("human", "thanks"),
                    Turn("assistant", "Welcome."),
                ],
                "claude.ai",
            )
        )
    assert suggest_scopes(chats, Config()) == []


def test_one_business_in_most_chats_is_reported_as_one_business_and_no_scopes_are_advised(tmp_path):
    chats = []
    for i in range(8):
        chats.append(
            {
                "uuid": f"u{i}",
                "name": f"Saltcrest Bakery note {i}" if i < 3 else f"Saltcrest note {i}",
                "created_at": f"2026-03-{i + 1:02d}T10:00:00Z",
                "chat_messages": [
                    {
                        "uuid": f"a{i}",
                        "sender": "human",
                        "text": "Write a note for Saltcrest Bakery." if i < 3 else "Write a note for saltcrest.",
                        "created_at": "2026-03-01T10:00:00Z",
                    },
                    {"uuid": f"b{i}", "sender": "assistant", "text": DRAFT, "created_at": "2026-03-01T10:00:10Z"},
                    {
                        "uuid": f"c{i}",
                        "sender": "human",
                        "text": "Use British spelling.",
                        "created_at": "2026-03-01T10:00:20Z",
                    },
                    {"uuid": f"d{i}", "sender": "assistant", "text": "Done.", "created_at": "2026-03-01T10:00:30Z"},
                ],
            }
        )
    src = tmp_path / "e"
    src.mkdir()
    (src / "conversations.json").write_text(json.dumps(chats), encoding="utf-8")
    env = {"PYTHONPATH": str(ROOT / "src"), "PATH": "/usr/bin:/bin"}
    r = subprocess.run(
        [sys.executable, "-m", "tonebank", "harvest", str(src)], capture_output=True, text=True, cwd=tmp_path, env=env
    )
    assert r.returncode == 0, r.stderr
    assert "scopes are not needed" in r.stdout and "tonebank scopes" not in r.stdout
    r = subprocess.run(
        [sys.executable, "-m", "tonebank", "scopes", str(src)], capture_output=True, text=True, cwd=tmp_path, env=env
    )
    assert "scopes are not needed" in r.stdout


def test_a_name_that_heads_capitalised_chat_titles_but_is_typed_in_lower_case_is_suggested(tmp_path):
    from tonebank.parsers import load_claude_ai

    subprocess.run([sys.executable, str(ROOT / "tests" / "realistic" / "rev12_make.py"), str(tmp_path)], check=True)
    convs, _ = load_claude_ai(tmp_path / "export.zip")
    names = [s.keywords[0] for s in suggest_scopes(convs, Config())]
    assert names == ["Ääni", "Quenby", "Đorđević", "Ardán"] or sorted(names) == sorted(
        ["Ääni", "Quenby", "Đorđević", "Ardán"]
    )


# ------------------------------------------------------------------ L: phrasings


def test_self_corrections_on_a_limit_keep_the_corrected_value():
    assert self_correct("keep it under 120 words, actually no, 100") == "keep it under 100 words."
    assert self_correct("keep it under 70 words no sorry 80 words") == "keep it under 80 words."


def test_typos_of_rule_words_are_read_as_the_word():
    assert fix_typos("no exclamtion marks at all") == "no exclamation marks at all"
    assert fix_typos("use brittish spelling") == "use british spelling"
    assert fix_typos("formally yours") == "formally yours"


def _rules(fix, draft="Our wholesome hotel is the gold standard, serene and tranquil."):
    from tonebank.detect import analyse

    turns = [
        Turn("human", "write"),
        Turn("assistant", draft),
        Turn("human", fix),
        Turn("assistant", "Ok, shorter rewrite."),
    ]
    found, _ = analyse(Conversation("x", "t", None, turns, "claude.ai"), 3)
    return [r for tc in found for r in tc.rules]


@pytest.mark.parametrize(
    "fix, expected",
    [
        ("dont say wholesome its twee", ["Never use 'wholesome'."]),
        ("no exclamtion marks at all", ["No exclamation marks."]),
        ("Never sign off with cheers anymore", ["Never end with 'Cheers'."]),
        ("Don't end with a question.", ["Don't end with a question."]),
        ("it's we now, not I", ["Write in the first person plural ('we', not 'I')."]),
        ("I said no serene", ["Never use 'serene'."]),
        ("Not gold standard.", ["Never use 'gold standard'."]),
        ("less formal comma people are nervous enough", ["Make it less formal."]),
        ("Less formal please, the regulars hate stiff emails.", ["Make it less formal."]),
        (
            "Avoid unrivalled, first-rate and top-tier.",
            ["Never use 'unrivalled'.", "Never use 'first-rate'.", "Never use 'top-tier'."],
        ),
    ],
)
def test_missed_phrasings_from_review_12(fix, expected):
    assert _rules(fix) == expected


def test_always_say_a_bare_word_is_a_request_for_it():
    assert [r.value for r in rulekinds.structured_rules("Always say artisan when you describe the bread.")] == [
        "artisan"
    ]


# ------------------------------------------------------------------ L5, L7 and the lists


def test_every_rule_left_out_is_counted_not_every_pair(tmp_path):
    items = [
        item("everywhere", "general", t, seen=2)
        for t in (
            "Use American spelling.",
            "Use British spelling.",
            "Keep it under 50 words.",
            "Keep it under 90 words.",
            "No emojis.",
            "Use at most 2 emojis.",
        )
    ]
    rep = B.build(items, Config(), tmp_path / "o", tmp_path / "o" / "skills", today="2026-12-04")
    assert len(rep.disputes) == 3 and len(set(rep.left_out)) == 6


def test_no_changes_message_counts_rules_and_the_exit_line_is_unambiguous(tmp_path, capsys):
    from tonebank.cli import EXIT_HELP, main

    cpath = tmp_path / "tonebank" / "candidates.md"
    cpath.parent.mkdir()
    cpath.write_text(
        "<!-- tonebank:candidates v1 -->\n\n## Scope: everywhere\n\n### Task: general\n\n"
        + "".join(
            f"- [x] {t}\n"
            for t in ("Use American spelling.", "Use British spelling.", "No emojis.", "Use at most 2 emojis.")
        )
    )
    assert main(["build", "--out", str(tmp_path / "tonebank"), "--no-zip"]) == 1  # nothing could be built
    assert "but 4 ticked rule(s) are not in them" in capsys.readouterr().out
    assert "sits under no" in EXIT_HELP and "without --strict those are listed and the build exits 0" in EXIT_HELP


def test_the_readme_size_bullet_does_not_repeat_itself():
    assert README.count("An export in which every chat is full of corrections will take longer") == 1


def test_recency_is_the_same_under_any_hash_seed(tmp_path):
    code = (
        "import sys; sys.path.insert(0,'tests')\n"
        "from test_round12 import _chat,_items\n"
        "ch=[_chat(1,'2026-01-05','Use American spelling.'),_chat(2,'2026-01-09','Use American spelling.'),"
        "_chat(3,'2026-09-09','Use British spelling.'),_chat(4,'2026-02-01','Use at most 4 hashtags.'),"
        "_chat(5,'2026-03-01','Use at most 2 hashtags.'),_chat(6,'2026-04-01','Use at most 4 hashtags.'),"
        "_chat(7,'2026-05-01','Use at most 2 hashtags.')]\n"
        "from tonebank.cli import _resolved_items\n"
        "i,c,s=_items(ch)\n"
        "print([(x.text,x.checked,x.held,x.superseded) for x in i],c,s)\n"
    )
    outs = {
        subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            cwd=ROOT,
            env={"PYTHONPATH": str(ROOT / "src"), "PYTHONHASHSEED": seed, "PATH": "/usr/bin:/bin"},
        ).stdout
        for seed in ("0", "1", "4242")
    }
    assert len(outs) == 1 and "British" in outs.pop()
