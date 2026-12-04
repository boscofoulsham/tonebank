"""Regression tests for independent review round 11 (accepted drafts, whole-skill conflicts, unplaced rules, phrasings).

Each test fails on the round-10 code (56d01be).
"""

import json
import re
import sys
from pathlib import Path

import pytest
from conftest import make_conv
from test_round1 import cli, item

from tonebank import build as B
from tonebank import candidates as cand
from tonebank import classify, rulekinds
from tonebank.config import Config, parse_config
from tonebank.harvest import harvest
from tonebank.models import Conversation, Turn
from tonebank.scopes import suggest_scopes
from tonebank.termclash import term_key

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
sys.path.insert(0, str(Path(__file__).parent))

# ------------------------------------------------------------------ H1: the whole of every accepted draft is read

LONG = (
    "Hello friends, the shop is open every day this week and we have plenty of stock on the shelves. "
    "Our curated selection changes with the seasons, and the staff are always glad to help you choose. "
    "Come in, have a look round, and tell us what you think of the new range before the weekend."
)


def _chat(i, title, fix, draft="Dear sir, we hope this finds you well.", final="Done.", first="Write a note."):
    turns = [Turn("human", first), Turn("assistant", draft), Turn("human", fix), Turn("assistant", final)]
    return Conversation(f"c{i}", title, None, turns, "claude.ai")


CFG = parse_config(
    {"scopes": {"a": {"keywords": ["Acme"]}, "b": {"keywords": ["Bolt"]}, "c": {"keywords": ["Cobalt"]}}}
)


def _ban_chats():
    return [
        _chat(1, "Acme note", "Never use 'curated'. Too formal."),
        _chat(2, "Acme reply", "Never use 'curated'. Too long."),
        _chat(3, "Bolt note", "Never use 'curated'. Too formal."),
        _chat(4, "Bolt reply", "Never use 'curated'. Too long."),
    ]


def _scopes_of(res, text):
    return sorted(c.scope for c in res.candidates if c.text == text)


def test_a_ban_is_promoted_when_no_other_scope_uses_the_word():
    res = harvest(_ban_chats(), CFG)
    assert "everywhere" in _scopes_of(res, "Never use 'curated'.")


def test_a_ban_is_not_promoted_when_another_scopes_accepted_draft_uses_the_word_anywhere_in_it():
    # the word is in the middle of a long draft, far from any excerpt the pair would show
    convs = [*_ban_chats(), _chat(5, "Cobalt note", "lovely thanks", draft=LONG, final=LONG)]
    res = harvest(convs, CFG)
    assert "everywhere" not in _scopes_of(res, "Never use 'curated'.")
    assert _scopes_of(res, "Never use 'curated'.") == ["a", "b"]


def test_the_accepted_drafts_of_chats_that_match_no_scope_count_too():
    convs = [*_ban_chats(), _chat(5, "Gardening", "thanks", draft=LONG, final=LONG)]
    res = harvest(convs, CFG)
    assert "everywhere" not in _scopes_of(res, "Never use 'curated'.")


def test_a_draft_the_user_corrected_away_does_not_block_the_ban():
    convs = [*_ban_chats(), _chat(5, "Cobalt note", "Never use 'curated'.", draft=LONG, final="Short note.")]
    res = harvest(convs, CFG)
    assert "everywhere" in _scopes_of(res, "Never use 'curated'.")


def _cfg_ab():
    return parse_config({"scopes": {"a": {"keywords": ["Acme"]}, "c": {"keywords": ["Cobalt"]}}})


def test_build_warns_when_a_promoted_ban_appears_in_any_scopes_accepted_drafts(tmp_path):
    items = [item("everywhere", "general", "Never use 'curated'.", seen=3), item("a", "general", "Make it shorter.")]
    drafts = {"c": [term_key(LONG)], "a": [term_key("A plain note.")]}
    rep = B.build(items, _cfg_ab(), tmp_path / "o", tmp_path / "o" / "s", today="2026-12-04", drafts=drafts)
    assert len(rep.clashes) == 1
    assert "'curated'" in rep.clashes[0] and "accepted drafts in c" in rep.clashes[0]
    none = B.build(items, _cfg_ab(), tmp_path / "p", tmp_path / "p" / "s", today="2026-12-04", drafts={})
    assert none.clashes == []


def test_harvest_saves_the_drafts_and_strict_build_fails_on_them(tmp_path):
    cfg = tmp_path / "tonebank.toml"
    cfg.write_text('[scopes.c]\nkeywords = ["Cobalt"]\n[scopes.a]\nkeywords = ["Acme"]\n', encoding="utf-8")
    exp = tmp_path / "export"
    exp.mkdir()
    conv = [
        make_conv("u1", "Cobalt note", [("human", "Write a note."), ("assistant", LONG), ("human", "lovely thanks")]),
        make_conv("u2", "Acme note", [("human", "Write a note."), ("assistant", "Hi."), ("human", "Too formal.")]),
    ]
    (exp / "conversations.json").write_text(json.dumps(conv), encoding="utf-8")
    r = cli("harvest", str(exp), "--config", str(cfg), cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    saved = json.loads((tmp_path / "tonebank" / "drafts.json").read_text(encoding="utf-8"))
    assert term_key("curated") in " ".join(saved["scopes"]["c"])
    md = tmp_path / "tonebank" / "candidates.md"
    md.write_text(
        md.read_text(encoding="utf-8").replace(
            "## Scope: a\n",
            "## Scope: everywhere\n\n### Task: general\n\n- [x] Never use 'curated'.\n\n## Scope: a\n",
            1,
        ),
        encoding="utf-8",
    )
    bad = cli("build", "--config", str(cfg), "--no-zip", "--strict", cwd=tmp_path)
    assert bad.returncode == 1 and "accepted drafts in c use it" in bad.stderr, bad.stderr
    lax = cli("build", "--config", str(cfg), "--no-zip", "--force", cwd=tmp_path)
    assert lax.returncode == 0 and "accepted drafts in c use it" in lax.stderr


def test_the_readme_says_what_the_draft_check_reads():
    assert "whole text of every accepted draft" in README and "drafts.json" in README


# ------------------------------------------------------------------ H2: a skill never holds both sides of a conflict

NO_SCOPES = Config()


def _ticked(*rows):
    return [
        cand.Item("everywhere", task, text, True, None, n, n, f'"Chat {text[:6]}" (2026-03-01)')
        for task, text, n in rows
    ]


@pytest.mark.parametrize(
    "a, b",
    [
        ("Use British spelling.", "Use American spelling."),
        ("No emojis.", "Use at most 2 emojis."),
        ("Keep it under 90 words.", "Keep it under 60 words."),
        ("Make it more formal.", "Make it less formal."),
        ("Open with 'Hi team'.", "Open with 'Hey there'."),
        ("Sign off with 'Cheers, Sam'.", "Sign off with 'Best, Ali'."),
        ("No exclamation marks.", "Use at most 2 exclamation marks."),
        ("Write in the first person singular ('I', not 'we').", "Write in the first person plural ('we', not 'I')."),
    ],
)
def test_two_contradicting_rules_in_different_task_sections_are_both_left_out(tmp_path, a, b):
    items = _ticked(("email", a, 2), ("general", b, 3), ("general", "Make it warmer.", 2))
    rep = B.build(items, NO_SCOPES, tmp_path / "o", tmp_path / "o" / "s", today="2026-12-04")
    text = (tmp_path / "o" / "s" / "everywhere-style" / "SKILL.md").read_text(encoding="utf-8")
    assert a not in text and b not in text and "Make it warmer." in text
    assert len(rep.disputes) == 1 and a in rep.disputes[0] and b in rep.disputes[0]
    assert "seen in 2 chats" in rep.disputes[0] and "Chat" in rep.disputes[0]  # which chats they came from


def test_the_reviewers_hand_ticks_build_neither_side(tmp_path):
    items = _ticked(
        ("email", "Use British spelling.", 2),
        ("general", "Use American spelling.", 2),
        ("general", "No emojis.", 2),
        ("general", "Use at most 2 emojis.", 2),
        ("general", "Never use 'synergy'.", 2),
    )
    rep = B.build(items, NO_SCOPES, tmp_path / "o", tmp_path / "o" / "s", today="2026-12-04")
    text = (tmp_path / "o" / "s" / "everywhere-style" / "SKILL.md").read_text(encoding="utf-8")
    assert "synergy" in text and "spelling" not in text and "emoji" not in text
    assert len(rep.disputes) == 2


def test_with_split_by_task_a_task_rule_only_conflicts_with_general_rules_and_its_own_task(tmp_path):
    items = _ticked(("email", "Use British spelling.", 2), ("docs", "Use American spelling.", 2))
    rep = B.build(items, NO_SCOPES, tmp_path / "o", tmp_path / "o" / "s", today="2026-12-04", split_by_task=True)
    assert rep.disputes == []
    items = _ticked(("email", "Use British spelling.", 2), ("general", "Use American spelling.", 2))
    rep = B.build(items, NO_SCOPES, tmp_path / "p", tmp_path / "p" / "s", today="2026-12-04", split_by_task=True)
    assert len(rep.disputes) == 1


def test_a_rule_repeated_with_the_same_value_is_not_a_conflict(tmp_path):
    items = _ticked(("email", "Use British spelling.", 2), ("general", "Use British spelling.", 3))
    rep = B.build(items, NO_SCOPES, tmp_path / "o", tmp_path / "o" / "s", today="2026-12-04")
    assert rep.disputes == []


def _two_sided_export(write_export):
    convs = []
    for i, (fix, title) in enumerate(
        [("Use British spelling.", "Chat A1"), ("Use British spelling.", "Chat A2")]
        + [("Use American spelling.", "Chat B1"), ("Use American spelling.", "Chat B2"), ("Make it warmer.", "Chat W1")]
        + [("Make it warmer.", "Chat W2")]
    ):
        convs.append(
            make_conv(
                f"u{i}",
                title,
                [("human", "Write an email."), ("assistant", "Dear sir, we hope this finds you well."), ("human", fix)],
            )
        )
    return write_export(convs)


def test_harvest_ticks_neither_of_two_contradicting_rules_and_lists_them(tmp_path, write_export):
    r = cli("harvest", str(_two_sided_export(write_export)), cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    assert "left unticked" in r.stdout and "Conflicts to resolve" in r.stdout
    md = (tmp_path / "tonebank" / "candidates.md").read_text(encoding="utf-8")
    head, _, _ = md.partition("\n## Scope: ")
    assert "## Conflicts to resolve" in head
    assert (
        "Use British spelling." in head and "Use American spelling." in head and "Chat A1" in head and "Chat B2" in head
    )
    ticked = [ln for ln in md.splitlines() if ln.startswith("- [x]")]
    assert ticked == ["- [x] Make it warmer. <!-- id:" + ticked[0].split("id:")[1]]
    printed = int(re.search(r"(\d+) high-confidence rules? pre-ticked", r.stdout).group(1))
    assert printed == len(ticked)


def test_build_says_so_and_strict_fails_when_both_are_ticked(tmp_path, write_export):
    cli("harvest", str(_two_sided_export(write_export)), cwd=tmp_path)
    md = tmp_path / "tonebank" / "candidates.md"
    md.write_text(
        re.sub(
            r"^- \[ \] (Use (?:British|American) spelling\.)", r"- [x] \1", md.read_text(encoding="utf-8"), flags=re.M
        ),
        encoding="utf-8",
    )
    lax = cli("build", "--no-zip", cwd=tmp_path)
    assert lax.returncode == 0 and "Conflicts to resolve" in lax.stderr and "Use British spelling." in lax.stderr
    skill = (tmp_path / "tonebank" / "skills" / "everywhere-style" / "SKILL.md").read_text(encoding="utf-8")
    assert "spelling" not in skill
    strict = cli("build", "--no-zip", "--strict", "--force", cwd=tmp_path)
    assert strict.returncode == 1 and "--strict" in strict.stderr


def test_the_readme_says_what_a_conflict_does():
    assert "Conflicts to resolve" in README
    assert "cannot both be kept" not in README
    assert "keeps the one seen in more chats" not in README


# ------------------------------------------------------------------ M1: a ticked rule is never silently ignored


def test_a_rule_directly_under_a_scope_heading_is_that_scopes_general_rule():
    md = "## Scope: everywhere\n\n- [x] Never use 'synergy'.\n- [x] Keep it short.\n\n### Task: email\n\n- [x] Be warm.\n"
    items, _ = cand.parse(md)
    assert [(i.scope, i.task, i.text) for i in items] == [
        ("everywhere", "general", "Never use 'synergy'."),
        ("everywhere", "general", "Keep it short."),
        ("everywhere", "email", "Be warm."),
    ]


def test_build_uses_a_rule_written_under_the_scope_heading(tmp_path):
    out = tmp_path / "tonebank"
    out.mkdir()
    (out / "candidates.md").write_text(
        "## Scope: everywhere\n\n- [x] Never use 'synergy'.\n\n### Task: email\n\n- [x] Be warm.\n", encoding="utf-8"
    )
    r = cli("build", "--no-zip", cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    assert "synergy" in (out / "skills" / "everywhere-style" / "SKILL.md").read_text(encoding="utf-8")
    again = cli("build", "--no-zip", cwd=tmp_path)
    assert "No changes: skills already match the ticked rules." in again.stdout


def test_a_ticked_rule_outside_every_scope_is_listed_and_build_exits_non_zero(tmp_path):
    out = tmp_path / "tonebank"
    out.mkdir()
    (out / "candidates.md").write_text(
        "- [x] Never use 'synergy'.\n\n## Scope: everywhere\n\n### Task: email\n\n- [x] Be warm.\n", encoding="utf-8"
    )
    r = cli("build", "--no-zip", cwd=tmp_path)
    assert r.returncode == 1
    assert "Never use 'synergy'." in r.stderr and "not applied" in r.stderr
    again = cli("build", "--no-zip", cwd=tmp_path)
    assert again.returncode == 1 and "No changes: skills already match" not in again.stdout
    assert "Never use 'synergy'." in again.stderr


def test_no_changes_is_never_printed_while_a_ticked_rule_is_left_out(tmp_path):
    out = tmp_path / "tonebank"
    out.mkdir()
    (out / "candidates.md").write_text(
        "## Scope: everywhere\n\n### Task: email\n\n- [x] Use British spelling.\n- [x] Use American spelling.\n"
        "- [x] Be warm.\n",
        encoding="utf-8",
    )
    cli("build", "--no-zip", cwd=tmp_path)
    again = cli("build", "--no-zip", cwd=tmp_path)
    assert "No changes: skills already match" not in again.stdout
    assert "not in them" in again.stdout


def test_the_candidates_instructions_name_the_heading():
    md = cand.render([item("a", "email", "Be warm.")], {}, ["a"])
    assert "under a `### Task:` heading" in md and "directly" in md and "`## Scope:`" in md


# ------------------------------------------------------------------ L1-L6


def _rules(fix, draft="Hello, we hope this finds you well, leverage the synergy."):
    from test_round7 import found

    return found(fix, draft)


def test_l2_every_item_of_a_comma_list_ban_is_kept():
    want = ["Never use 'beautiful'.", "Never use 'curated'.", "Never use 'heritage'."]
    for fix in (
        "Never use beautiful, curated or heritage.",
        "Never use beautiful, curated, and heritage.",
        "Never use beautiful, curated, or heritage.",
        "dont use beautiful, curated or heritage",
    ):
        assert _rules(fix) == want, fix
    assert _rules("dont say magical, every photographer says magical") == ["Never use 'magical'."]


def test_l4_a_self_correcting_value_keeps_the_corrected_one():
    draft = "Hello.\n\nStay sweet, Tove"
    assert _rules("sign off cheers, tove. no wait: stay sweet, tove", draft) == ["Sign off with 'Stay sweet, Tove'."]
    assert _rules("sign off cheers comma tove full stop no wait colon stay sweet comma tove", draft) == [
        "Sign off with 'Stay sweet, Tove'."
    ]
    assert _rules("keep it under 90 words. actually make that 60 words") == ["Keep it under 60 words."]
    assert _rules("open with hi there, actually open with hello") == ["Open with 'Hello'."]
    assert _rules("sign off with Best, Sam. Actually, that is all") == ["Sign off with 'Best, Sam'."]


def test_l5_a_class_chat_is_not_a_code_chat():
    yoga = Conversation(
        "y",
        "Morning class promo post",
        None,
        [
            Turn("human", "Write an snapboard post about the morning class."),
            Turn("assistant", "Join us for the morning class at seven."),
            Turn("human", 'Always use the word "ritual" when you describe the morning class.'),
        ],
        "claude.ai",
    )
    assert classify.classify_task(yoga) != "code"
    code = Conversation(
        "c",
        "Python class",
        None,
        [Turn("human", "class Account(Base):\n    pass\nWhy does this class fail?"), Turn("assistant", "Because.")],
        "claude.ai",
    )
    assert classify.classify_task(code) == "code"


def test_l6_the_round6_reviewers_phrase_is_gone():
    phrase = "roll" + " well"
    paths = [*(ROOT / "src").rglob("*.py"), ROOT / "README.md", *(ROOT / "tests").rglob("*")]
    hits = [
        str(p)
        for p in paths
        if p.is_file()
        and p.suffix in (".py", ".md", ".json")
        and p.name != "test_round11.py"
        and phrase in p.read_text(encoding="utf-8").lower()
    ]
    assert hits == []
    guard = (ROOT / "tests" / "test_examples_readme.py").read_text(encoding="utf-8")
    assert '"roll" + " well"' in guard


@pytest.mark.parametrize(
    "fix, want",
    [
        ("brittish spelling please, organised and flavour", ["Use British spelling."]),
        ("Use brittish spelling", ["Use British spelling."]),
        (
            "make it under 90 words and use British spelling, also its I not we, theres only me",
            ["Keep it under 90 words.", "Use British spelling.", "Write in the first person singular ('I', not 'we')."],
        ),
        ("we -> I, its just me", ["Write in the first person singular ('I', not 'we')."]),
        ("its me not us", ["Write in the first person singular ('I', not 'we')."]),
        ("its i not we", ["Write in the first person singular ('I', not 'we')."]),
        ("subject under 50 characters, in the imperative mood", None),
        ("too many exclamation marks comma two at most", ["Use at most 2 exclamation marks."]),
        ("Don't start sentences with So.", ["Never start a sentence with 'So'."]),
        ("Never start a sentence with So.", ["Never start a sentence with 'So'."]),
    ],
)
def test_l3_phrasings_the_reviewer_found_missing(fix, want):
    got = _rules(fix)
    if want is None:
        assert "Use the imperative mood in commit subjects." in got
    else:
        assert got == want


def test_l3_a_multi_word_typo_takes_the_drafts_spelling():
    got = _rules("dont use witout further ado", "Hello, without further ado, we are thrilled.")
    assert got == ["Never use 'without further ado'."]


def test_l3_a_quoted_use_rule_is_one_rule_however_it_is_worded():
    a = _rules('Use "journey" like I said.')
    b = _rules('Always use "journey" for onboarding topics.')
    assert rulekinds.identity(a[0]) == rulekinds.identity(b[0]) == "use:journey"


def test_l1_a_name_typed_in_lower_case_and_only_capitalised_at_the_start_of_a_signoff_line_is_suggested():
    from realistic import evalset

    with __import__("tempfile").TemporaryDirectory() as d:
        convs = evalset.make("rev11_make.py", Path(d) / "x", "claude/projects")
    names = {s.name for s in suggest_scopes(convs)}
    assert {"brosund", "weissdorn", "bialka", "faelled"} <= names


# ------------------------------------------------------------------ the reviewer's export, kept as a regression set


def test_rev11_literal_and_corrected_numbers():
    from realistic import evalset

    for literal in (True, False):
        r = evalset.measure("rev11", literal=literal)
        assert r["pre"]["precision"] == 1.0, r["pre"]["wrong"]
        assert r["pre"]["recall"] >= 0.5 and r["all"]["recall"] >= 0.85


def test_rev11_curated_is_not_in_everywhere_on_the_corrected_path():
    from realistic import evalset

    skills = evalset.skills_of("rev11", literal=False)
    assert not any("curated" in r for r in skills.get("everywhere", [])), skills.get("everywhere")


def test_rev11_everywhere_has_no_conflicting_pair():
    from realistic import evalset

    skills = evalset.skills_of("rev11", literal=False, mode="all")
    for name, rules in skills.items():
        keys = [rk for r in rules if (rk := B.dispute_key(r)) is not None and rk[1] != "tone"]
        groups = {}
        for g, v in keys:
            groups.setdefault(g, set()).add(v)
        assert all(len(v) == 1 for v in groups.values()), (name, groups)


# ------------------------------------------------------------------ found while fixing: two bugs of my own


def test_the_draft_blob_of_the_first_scope_asked_for_is_that_scopes(tmp_path):
    """The first lookup builds the table for every scope; it must still answer for the scope that was asked."""
    from tonebank.cluster import _TermClash

    for first in ("x", "y"):
        tc = _TermClash([], {"x": [term_key("alpha beta")], "y": [term_key("gamma cosy delta")]})
        got = tc._blob(first)
        assert got.strip() == term_key({"x": "alpha beta", "y": "gamma cosy delta"}[first]).strip()


def test_two_sign_offs_that_differ_only_in_punctuation_are_one_value_and_the_commoner_stays(tmp_path):
    items = _ticked(
        ("email", "Sign off with 'Thanks, the Ledgerly team'.", 2),
        ("email", "Sign off with 'Thanks the Ledgerly team'.", 1),
        ("email", "Make it warmer.", 2),
    )
    rep = B.build(items, NO_SCOPES, tmp_path / "o", tmp_path / "o" / "s", today="2026-12-04")
    text = (tmp_path / "o" / "s" / "everywhere-style" / "SKILL.md").read_text(encoding="utf-8")
    assert "Thanks, the Ledgerly team" in text and "Thanks the Ledgerly team" not in text
    assert rep.disputes == [] and any("the same value" in n for n in rep.notes)


def test_build_says_when_the_draft_check_could_not_run(tmp_path):
    out = tmp_path / "tonebank"
    out.mkdir()
    (out / "candidates.md").write_text(
        "## Scope: everywhere\n\n### Task: email\n\n- [x] Never use 'synergy'.\n", encoding="utf-8"
    )
    r = cli("build", "--no-zip", cwd=tmp_path)
    assert r.returncode == 0 and "note: no drafts.json beside candidates.md" in r.stderr

