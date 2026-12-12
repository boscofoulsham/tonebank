import json
import re
from pathlib import Path

import pytest
import yaml

from tonebank import build as B
from tonebank import candidates as cand
from tonebank.config import Config, parse_config
from tonebank.errors import UserError
from tonebank.models import Pair
from tonebank.skillcheck import parse_frontmatter, validate_skill
from tonebank.topics import topic_of_rule


def items(*specs):
    out = []
    for scope, task, text, checked, seen in specs:
        out.append(
            cand.Item(
                scope,
                topic_of_rule(text),
                text,
                checked,
                None,
                seen=seen,
                writing=task,
                examples=[Pair("old way", "new way")],
            )
        )
    return out


def make_base():
    return items(
        ("bakery", "email", "Make it shorter.", True, 4),
        ("bakery", "email", "Keep it brief.", True, 2),  # near-duplicate of the first
        ("bakery", "email", "No emojis.", True, 3),
        ("bakery", "email", "Never say 'circle back'.", False, 9),
        ("bakery", "social", "No hashtags.", True, 2),
        ("everywhere", "general", "Avoid being too formal.", True, 1),
    )


def run(tmp_path, its=None, cfg=None, **kw):
    its = make_base() if its is None else its
    kw.setdefault("split_by_task", True)  # these tests are about one skill per (scope, task)
    return B.build(its, cfg or Config(), tmp_path / "out", tmp_path / "out" / "skills", today="2026-12-03", **kw)


def test_skill_name_rules():
    assert B.skill_name("Bike Shop", "email") == "bike-shop-email-style"
    n = B.skill_name("x" * 100, "general")
    assert len(n) <= 64 and n.endswith("-general-style")
    assert B.skill_name("---", "email") == "scope-email-style"


def test_collect_rules_dedupe_rank_and_unticked_excluded():
    rules = B.collect_rules(make_base())
    assert [r.text for r in rules[("bakery", "email")]] == ["Make it shorter.", "No emojis.", "Keep it brief."]
    assert ("bakery", "social") in rules


def test_build_writes_valid_skills(tmp_path):
    cfg = parse_config({"scopes": {"bakery": {"keywords": ["Crumb & Co", "sourdough"]}}})
    rep = run(tmp_path, cfg=cfg)
    assert sorted(rep.skills) == ["bakery-email-style", "bakery-social-style", "everywhere-general-style"]
    for name in rep.skills:
        p = tmp_path / "out" / "skills" / name / "SKILL.md"
        assert validate_skill(p) == []
        meta, body = parse_frontmatter(p.read_text())
        y = yaml.safe_load(p.read_text().split("---\n")[1])  # real YAML parse of the frontmatter
        assert y == {"name": name, "description": meta["description"]}
        assert 1 <= len(y["description"]) <= 1024
        assert re.search(r"^## (?:\w+ )*[Rr]ules$", body, re.M) and "## Source note" in body
    text = (tmp_path / "out" / "skills" / "bakery-email-style" / "SKILL.md").read_text()
    assert "1. Make it shorter." in text and "No emojis." in text
    assert "circle back" not in text and "Keep it brief" in text  # near-duplicates are not merged
    assert "Instead of: old way" in text and "Write: new way" in text
    assert "Crumb & Co" in text
    assert "counts only" in text
    style = (tmp_path / "out" / "STYLE.md").read_text()
    assert "## bakery" in style and "### Email" in style and "### Social post" in style


def test_description_limits_and_angle_brackets():
    cfg = parse_config({"scopes": {"x": {"keywords": ["<b>" + "k" * 50 + "</b>"] * 40}}})
    d = B.description_for("x", "email", cfg)
    assert len(d) <= 1024 and "<" not in d and ">" not in d
    assert B.description_for("everywhere", "code", Config()).startswith("Code and commit style rules")
    assert "for other" in B.description_for("other", "weird", Config())


def test_idempotent_second_build_changes_nothing(tmp_path):
    run(tmp_path)
    files = sorted(p for p in (tmp_path / "out").rglob("*") if p.is_file())
    before = {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in files}
    rep = run(tmp_path)
    assert rep.written == [] and rep.changes == []
    assert {p: (p.read_bytes(), p.stat().st_mtime_ns) for p in files} == before


def test_changelog_tracks_changes(tmp_path):
    run(tmp_path)
    cl = (tmp_path / "out" / B.CHANGELOG).read_text()
    assert "## Build 1 - 2026-12-03" in cl and "new skill bakery-email-style" in cl
    more = make_base() + items(("bakery", "email", "Sign off with 'Cheers'.", True, 5))
    more[2].checked = False  # drop "No emojis."
    rep = run(tmp_path, more)
    assert rep.changes == [
        "- bakery-email-style: +1 / -1 rules",
        "  - added: Sign off with 'Cheers'.",
        "  - removed: No emojis.",
    ]
    cl = (tmp_path / "out" / B.CHANGELOG).read_text()
    assert cl.index("## Build 2") < cl.index("## Build 1")
    assert json.loads((tmp_path / "out" / B.STATE_FILE).read_text())["build"] == 2


def test_no_accepted_rules(tmp_path):
    with pytest.raises(UserError, match="no accepted rules"):
        run(tmp_path, items(("a", "email", "Make it shorter.", False, 1)))


def test_user_edited_skill_is_not_overwritten(tmp_path):
    run(tmp_path)
    p = tmp_path / "out" / "skills" / "bakery-email-style" / "SKILL.md"
    p.write_text(p.read_text() + "\nMy own extra rule\n")
    changed = make_base() + items(("bakery", "email", "Sign off with 'Cheers'.", True, 5))
    rep = run(tmp_path, changed)
    assert rep.conflicts == [str(p)] and rep.written == []
    assert "My own extra rule" in p.read_text()
    assert (tmp_path / "out" / "skills" / "bakery-social-style" / "SKILL.md").exists()  # from the first build
    assert "Cheers" not in (tmp_path / "out" / "STYLE.md").read_text()  # nothing was rewritten
    rep = run(tmp_path, changed, force=True)
    assert rep.conflicts == [] and "My own extra rule" not in p.read_text()


def test_conflict_writes_nothing_at_all(tmp_path):
    out = tmp_path / "out"
    foreign = out / "skills" / "bakery-social-style" / "SKILL.md"
    foreign.parent.mkdir(parents=True)
    foreign.write_text("---\nname: bakery-social-style\ndescription: mine\n---\nhand-made\n")
    rep = run(tmp_path)
    assert rep.conflicts == [str(foreign)]
    assert foreign.read_text().endswith("hand-made\n")
    assert not (out / "STYLE.md").exists() and not (out / "skills" / "bakery-email-style").exists()


def test_unrelated_existing_style_md_is_protected(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    (out / "STYLE.md").write_text("my notes\n")
    assert run(tmp_path).conflicts == [str(out / "STYLE.md")]
    assert (out / "STYLE.md").read_text() == "my notes\n"


def test_dry_run_writes_nothing(tmp_path):
    rep = run(tmp_path, dry_run=True)
    assert rep.written and rep.dry_run
    assert not (tmp_path / "out").exists()


def test_retired_skill_kept_unless_pruned_and_never_if_edited(tmp_path):
    run(tmp_path)
    social = tmp_path / "out" / "skills" / "bakery-social-style" / "SKILL.md"
    fewer = [i for i in make_base() if i.task != "social"]
    rep = run(tmp_path, fewer)
    zsocial = tmp_path / "out" / "zips" / "bakery-social-style.zip"
    assert rep.retired == [str(social)] and social.exists() and zsocial.exists()
    assert "retired skill bakery-social-style" in rep.changes[0]
    rep = run(tmp_path, fewer)  # reported again, still not deleted
    assert rep.retired == [str(social)] and social.exists()
    rep = run(tmp_path, fewer, dry_run=True, prune=True)
    assert rep.removed == [str(social), str(zsocial)] and social.exists() and zsocial.exists()
    rep = run(tmp_path, fewer, prune=True)
    assert rep.removed == [str(social), str(zsocial)] and not social.exists() and not social.parent.exists()
    assert not zsocial.exists()
    assert run(tmp_path, fewer).retired == []


def test_edited_retired_skill_survives_prune(tmp_path):
    run(tmp_path)
    social = tmp_path / "out" / "skills" / "bakery-social-style" / "SKILL.md"
    social.write_text(social.read_text() + "\nedited\n")
    rep = run(tmp_path, [i for i in make_base() if i.task != "social"], prune=True)
    assert rep.removed == [] and rep.retired == [str(social)] and social.exists()


def test_deleted_output_is_regenerated(tmp_path):
    run(tmp_path)
    p = tmp_path / "out" / "skills" / "bakery-email-style" / "SKILL.md"
    p.unlink()
    rep = run(tmp_path)
    assert rep.written == [str(p)] and p.exists()


def test_hand_written_rules_and_source_note(tmp_path):
    its = items(("a", "email", "my rule without a count", True, None))
    run(tmp_path, its)
    text = (tmp_path / "out" / "skills" / "a-email-style" / "SKILL.md").read_text()
    assert "hand-written" in text and "My rule without a count." in text


def test_name_collision_is_an_error(tmp_path):
    its = items(("A b", "email", "Make it shorter.", True, 1), ("a-b", "email", "No emojis.", True, 1))
    with pytest.raises(UserError, match="same skill name|both become"):
        run(tmp_path, its)


def test_polish_callback_is_applied(tmp_path):
    calls = []

    def polish(name, rules):
        calls.append((name, list(rules)))
        return [r.replace("Make it shorter", "Be brief") for r in rules]

    run(tmp_path, polish=polish)
    assert ("bakery-email-style", ["Make it shorter.", "Keep it brief."]) in calls  # only free-text rules are polished
    assert "1. Be brief." in (tmp_path / "out" / "skills" / "bakery-email-style" / "SKILL.md").read_text()


def test_damaged_state_is_a_clear_error(tmp_path):
    out = tmp_path / "out"
    out.mkdir()
    (out / B.STATE_FILE).write_text("{nope")
    with pytest.raises(UserError, match="damaged"):
        run(tmp_path)


def test_validate_skill_catches_problems(tmp_path):
    def mk(name, front, body="text\n"):
        d = tmp_path / name
        d.mkdir(exist_ok=True)
        (d / "SKILL.md").write_text(front + body)
        return d / "SKILL.md"

    assert validate_skill(mk("ok-name", '---\nname: ok-name\ndescription: "d"\n---\n')) == []
    assert any(
        "must match directory" in p for p in validate_skill(mk("dir", "---\nname: other\ndescription: d\n---\n"))
    )
    for bad in ("Bad", "-bad", "bad-", "ba--d", "b_d"):
        assert validate_skill(mk("x", f"---\nname: {bad}\ndescription: d\n---\n")), bad
    assert any("max 64" in p for p in validate_skill(mk("y", f"---\nname: {'a' * 65}\ndescription: d\n---\n")))
    assert any("1024" in p for p in validate_skill(mk("z", f"---\nname: z\ndescription: {'d' * 1025}\n---\n")))
    assert any("required" in p for p in validate_skill(mk("w", "---\nname: w\n---\n")))
    assert any("angle" in p for p in validate_skill(mk("v", "---\nname: v\ndescription: <b>\n---\n")))
    assert any("unknown" in p for p in validate_skill(mk("u", "---\nname: u\ndescription: d\nfoo: 1\n---\n")))
    assert any("empty" in p for p in validate_skill(mk("t", "---\nname: t\ndescription: d\n---\n", "  \n")))
    assert validate_skill(mk("s", "name: s\n"))[0].startswith("missing or malformed")
    assert validate_skill(Path(tmp_path / "nope" / "SKILL.md"))[0].startswith("cannot read")
    assert parse_frontmatter("---\nbroken line\n---\nbody\n") is None
    assert parse_frontmatter('---\nname: "unterminated\n---\nb\n') is None


# ---------------------------------------------------------------- conflicts are warned about, never resolved


def _it(scope, text, writing="email", checked=True, topic=None, quote=""):
    return cand.Item(scope, topic or topic_of_rule(text), text, checked, None, seen=1, writing=writing, quote=quote)


def test_two_ticked_rules_of_one_topic_that_disagree_are_both_built_and_warned_about(tmp_path):
    its = [
        _it("a", "Sign off with 'Kind regards, Mo'."),
        _it("a", "Sign off with 'Best, Mo'."),
        _it("a", "Keep it under 100 words."),
    ]
    rep = run(tmp_path, its, split_by_task=False)
    assert len(rep.warnings) == 1 and "sign-off" in rep.warnings[0]
    text = (tmp_path / "out" / "skills" / "a-style" / "SKILL.md").read_text()
    assert "Kind regards, Mo" in text and "Best, Mo" in text  # tonebank does not choose


@pytest.mark.parametrize(
    "a,b,conflict",
    [
        (("Sign off with 'X, Mo'.", "email", ""), ("Sign off with 'Y, Mo'.", "email", ""), True),
        (
            ("Sign off with 'X, Mo'.", "email", ""),
            ("Sign off with 'X, Mo'.", "email", ""),
            False,
        ),  # the same rule twice
        # `writing` is only a guess: two values that disagree are warned about whatever it says
        (
            ("Sign off with 'X, Mo'.", "email", ""),
            ("Sign off with 'Y, Mo'.", "social", "From now on sign off Y."),
            True,
        ),
        (("Use the first person singular.", "email", ""), (" Use the first person plural.", "social", ""), True),
        (("Keep it under 100 words.", "email", ""), ("Keep it under 40 words.", "social", ""), True),
        # unless the user's own words limit one of them to a kind of writing or an occasion
        (
            ("Keep it under 100 words.", "email", ""),
            ("Keep it under 40 words.", "social", "Posts: 40 words at most."),
            False,
        ),
        (
            ("Keep it under 350 words.", "general", "Keep it under 350 words from now on."),
            ("Keep it under 50 words.", "social", "On Snapboard, 50 words."),
            False,
        ),
        (("Never use 'raw'.", "email", ""), ("You may use 'raw' again.", "email", ""), True),
        (
            ("Never use 'raw'.", "email", ""),
            ("You may use 'raw' again.", "email", "'Raw' is fine when it's the product name."),
            False,
        ),
        (("Never use 'raw'.", "email", ""), ("Never use 'cooked'.", "email", ""), False),  # another phrase, other topic
        (("No emojis.", "general", ""), ("Use at most 2 emojis.", "social", ""), True),
        (("Make it less formal.", "email", ""), ("Make it more formal.", "email", ""), True),
        (("Make it less formal.", "email", ""), ("Make it more casual.", "email", ""), False),
        (("Use British spelling.", "email", ""), ("Use American spelling.", "email", ""), True),
        (("Never use 'raw'.", "email", ""), ("Hashtags are your call now.", "email", ""), False),  # unrelated topics
        # a free-text rule that moves the same way as a limit is compatible with it
        (("Keep it under 120 words.", "email", ""), ("Make it shorter.", "email", ""), False),
        (("Keep it under 120 words.", "email", ""), ("Make it longer.", "email", ""), True),
    ],
)
def test_topic_conflicts(a, b, conflict):
    items = [_it("s", a[0].strip(), a[1], quote=a[2]), _it("s", b[0].strip(), b[1], quote=b[2])]
    for it in items:
        if "shorter" in it.text or "longer" in it.text:
            it.topic = "length"
    assert bool(B.topic_conflicts(items)) is conflict


def test_unticked_and_unscoped_rules_never_conflict():
    assert (
        B.topic_conflicts([_it("s", "Sign off with 'X, Mo'."), _it("s", "Sign off with 'Y, Mo'.", checked=False)]) == []
    )
    assert B.topic_conflicts([_it("s", "Sign off with 'X, Mo'."), _it("t", "Sign off with 'Y, Mo'.")]) == []


def test_a_ticked_statement_that_cannot_be_read_as_a_value_is_warned_about_beside_a_rule():
    items = [_it("s", "Use at most 3 hashtags."), _it("s", "Hashtags are your call now.", topic="hashtags")]
    assert len(B.topic_conflicts(items)) == 1
