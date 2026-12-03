"""Regression tests for the findings of independent review round 1 (REVIEW-1.md, F1-F13) and the two
usefulness additions (claude.ai zips, promotion of rules recurring across scopes).

Each test names its finding. New modules are imported inside the tests so that, against the code before
the fixes, every test fails on its own instead of the whole file failing to import.
"""

import json
import os
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

import pytest
from conftest import make_conv

from tonebank import candidates as cand
from tonebank import cluster, detect
from tonebank.config import Config, parse_config
from tonebank.models import Occurrence, Pair

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"
SRC_ENV = {"PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8", "PATH": os.environ.get("PATH", "")}


def cli(*args, cwd, env=None):
    return subprocess.run(
        [sys.executable, "-m", "tonebank", *args],
        capture_output=True,
        text=True,
        cwd=cwd,
        env=env or SRC_ENV,
        encoding="utf-8",
    )


def tick_all(path: Path) -> None:
    path.write_text(path.read_text(encoding="utf-8").replace("- [ ]", "- [x]"), encoding="utf-8")


def item(scope, task, text, checked=True, seen=2, examples=()):
    return cand.Item(scope, task, text, checked, None, seen, seen, "", examples=list(examples))


def skill_path(tmp_path, name):
    return tmp_path / "out" / "skills" / name / "SKILL.md"


def build(tmp_path, items, **kw):
    from tonebank import build as B

    out = tmp_path / "out"
    return B.build(items, kw.pop("cfg", Config()), out, kw.pop("skills_dir", out / "skills"), today="2026-12-03", **kw)


# ------------------------------------------------------------------ F1


SHORT = "Hi Sam, thanks for the order."
LONG = (
    "Hi Sam, thank you so much for your order, we really appreciate it and we will be in touch very soon "
    "with all the details you need about delivery."
)


@pytest.mark.parametrize(
    "rule",
    ["Avoid being too long.", "Too long.", "It's too wordy.", "Avoid being too verbose.", "Stop being long-winded."],
)
def test_f1_too_long_rule_rejects_a_longer_next_draft(rule):
    assert detect.build_pair(SHORT, LONG, rule) is None


@pytest.mark.parametrize("rule", ["Avoid being too long.", "Make it shorter."])
def test_f1_too_long_rule_accepts_a_shorter_next_draft(rule):
    pair = detect.build_pair(LONG, SHORT, rule)
    assert pair is not None and pair.after == SHORT


def test_f1_longer_rule_still_wants_a_longer_draft():
    assert detect.build_pair(SHORT, LONG, "Make it longer.") is not None
    assert detect.build_pair(LONG, SHORT, "Make it longer.") is None


def test_f1_bundled_data_has_no_longer_example_for_too_long(tmp_path):
    r = cli("harvest", str(EX / "claude-export.zip"), "--config", str(EX / "tonebank.toml"), cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    text = (tmp_path / "tonebank" / "candidates.md").read_text(encoding="utf-8")
    block = text.split("Avoid being too long.", 1)[1].split("\n- [", 1)[0]
    assert "Light rain jacket" not in block


# ------------------------------------------------------------------ F2


def test_f2_claude_code_flag_without_claude_code_installed_warns_and_continues(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    env = {**SRC_ENV, "HOME": str(home)}
    r = cli("harvest", str(EX / "claude-export.zip"), "--claude-code", cwd=tmp_path, env=env)
    assert r.returncode == 0, r.stderr
    assert "warning:" in r.stderr and "continuing without it" in r.stderr
    assert (tmp_path / "tonebank" / "candidates.md").is_file()
    assert "Read 12 conversations" in r.stdout


def test_f2_claude_code_flag_alone_with_no_sources_is_still_an_error(tmp_path):
    home = tmp_path / "home"
    home.mkdir()
    r = cli("harvest", "--claude-code", cwd=tmp_path, env={**SRC_ENV, "HOME": str(home)})
    assert r.returncode == 2 and "Traceback" not in r.stderr and not (tmp_path / "tonebank").exists()


def test_f2_explicit_claude_code_dir_that_is_missing_is_an_error(tmp_path):
    r = cli("harvest", str(EX / "claude-export.zip"), "--claude-code-dir", str(tmp_path / "nope"), cwd=tmp_path)
    assert r.returncode == 2 and "not found" in r.stderr


# ------------------------------------------------------------------ F3


def test_f3_skill_makes_no_false_privacy_claim(tmp_path):
    build(tmp_path, [item("bakery", "email", "Make it shorter.", examples=[Pair("a long old draft", "short")])])
    text = skill_path(tmp_path, "bakery-email-style").read_text(encoding="utf-8")
    assert "no conversation content" not in text.lower()
    assert "redacted excerpts from your own chats" in text and "read them before you share" in text


def test_f3_no_examples_option_leaves_chat_text_out(tmp_path):
    build(
        tmp_path,
        [item("bakery", "email", "Make it shorter.", examples=[Pair("SECRET-BEFORE", "SECRET-AFTER")])],
        examples=False,
    )
    text = skill_path(tmp_path, "bakery-email-style").read_text(encoding="utf-8")
    assert "SECRET" not in text and "Instead of" not in text
    assert "excerpts" not in text and "counts only" in text


def test_f3_no_examples_flag_on_the_cli(tmp_path):
    cli("harvest", str(EX / "claude-export.zip"), "--config", str(EX / "tonebank.toml"), cwd=tmp_path)
    tick_all(tmp_path / "tonebank" / "candidates.md")
    r = cli("build", "--no-examples", "--config", str(EX / "tonebank.toml"), cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    for p in (tmp_path / "tonebank" / "skills").glob("*/SKILL.md"):
        assert "Instead of" not in p.read_text(encoding="utf-8")


# ------------------------------------------------------------------ F4 and stamp.py


def test_f4_every_generated_file_carries_a_verifying_stamp(tmp_path):
    from tonebank import stamp

    build(tmp_path, [item("bakery", "email", "Make it shorter.")])
    text = skill_path(tmp_path, "bakery-email-style").read_text(encoding="utf-8")
    assert "generated by tonebank" in text and stamp.is_unedited(text)
    assert not stamp.is_unedited(text + "edit\n")
    assert not stamp.is_unedited(text.replace("Make it shorter", "Make it longer"))
    out = tmp_path / "out"
    for name in ("STYLE.md", "BUILD-CHANGELOG.md"):
        assert stamp.is_unedited((out / name).read_text(encoding="utf-8")), name


def test_f4_edit_is_protected_even_when_the_state_file_is_missing_or_elsewhere(tmp_path):
    skills = tmp_path / "shared-skills"
    items = [item("bakery", "email", "Make it shorter.")]
    build(tmp_path, items, skills_dir=skills)
    skill = skills / "bakery-email-style" / "SKILL.md"
    skill.write_text(skill.read_text(encoding="utf-8") + "\nmy hand edit\n", encoding="utf-8")
    # a different out folder means a different (empty) state file: the review's exact scenario
    other = tmp_path / "other"
    from tonebank import build as B

    rep = B.build(items, Config(), other, skills, today="2026-12-03")
    assert rep.conflicts == [str(skill)] and not rep.written
    assert "my hand edit" in skill.read_text(encoding="utf-8")
    # deleting the state file changes nothing either
    (tmp_path / "out" / ".tonebank-state.json").unlink()
    assert build(tmp_path, items, skills_dir=skills).conflicts == [str(skill)]
    assert "my hand edit" in skill.read_text(encoding="utf-8")


def test_f4_unedited_file_from_another_folder_is_regenerated(tmp_path):
    skills = tmp_path / "shared-skills"
    build(tmp_path, [item("bakery", "email", "Make it shorter.")], skills_dir=skills)
    from tonebank import build as B

    rep = B.build(
        [item("bakery", "email", "Make it shorter."), item("bakery", "email", "No emojis.")],
        Config(),
        tmp_path / "other",
        skills,
        today="2026-12-03",
    )
    assert rep.conflicts == [] and "2. No emojis." in (skills / "bakery-email-style" / "SKILL.md").read_text()


def test_f4_a_file_tonebank_did_not_write_is_never_overwritten(tmp_path):
    skill = tmp_path / "out" / "skills" / "bakery-email-style" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("---\nname: bakery-email-style\ndescription: mine\n---\nmine\n", encoding="utf-8")
    rep = build(tmp_path, [item("bakery", "email", "Make it shorter.")])
    assert rep.conflicts and skill.read_text(encoding="utf-8").endswith("mine\n")


def test_f4_forged_marker_without_valid_hash_is_not_trusted(tmp_path):
    skill = tmp_path / "out" / "skills" / "bakery-email-style" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("<!-- generated by tonebank 0.1.0; sha256=" + "0" * 64 + "; x -->\nmine\n", encoding="utf-8")
    assert build(tmp_path, [item("bakery", "email", "Make it shorter.")]).conflicts == [str(skill)]


def test_stamp_atomic_write_leaves_no_temp_files_and_survives_failure(tmp_path, monkeypatch):
    from tonebank import stamp

    p = tmp_path / "a" / "f.txt"
    stamp.atomic_write(p, "one")
    stamp.atomic_write(p, b"two")
    assert p.read_text() == "two" and [x.name for x in p.parent.iterdir()] == ["f.txt"]

    def boom(*a, **k):
        raise OSError("disk full")

    monkeypatch.setattr(os, "replace", boom)
    with pytest.raises(OSError):
        stamp.atomic_write(p, "three")
    assert p.read_text() == "two" and [x.name for x in p.parent.iterdir()] == ["f.txt"]


def test_stamp_placeholder_roundtrip():
    from tonebank import stamp

    s = stamp.stamp("head\n" + stamp.PLACEHOLDER + "body\n")
    assert stamp.PLACEHOLDER not in s and stamp.is_unedited(s) and stamp.after_stamp(s) == "body\n"
    assert stamp.after_stamp("no stamp") == "no stamp" and not stamp.is_unedited("no stamp")


# ------------------------------------------------------------------ F5


def test_f5_readme_limits_admit_content_instructions_are_false_positives():
    limits = (ROOT / "README.md").read_text(encoding="utf-8").split("## Limits", 1)[1]
    assert "Avoid the M4" in limits and "--min-seen 2" in limits
    assert "produce no rule" not in limits


@pytest.mark.parametrize(
    "text",
    [
        "Avoid the M4 please, it's always jammed on Fridays.",
        "I don't like sci-fi. Something historical?",
        "Stop at route 5, that's enough.",
    ],
)
def test_f5_these_content_instructions_really_are_detected(text):
    # documents the known false positive the README now admits; if it is ever fixed, update the README
    assert detect.score_turn(text)[0] >= 3


def test_f5_min_seen_hides_one_off_rules(tmp_path):
    r = cli(
        "harvest", str(EX / "claude-export.zip"), "--config", str(EX / "tonebank.toml"), "--min-seen", "2", cwd=tmp_path
    )
    assert r.returncode == 0
    text = (tmp_path / "tonebank" / "candidates.md").read_text(encoding="utf-8")
    assert "seen in 1 conversation" not in text and "seen in 5 conversations" in text


# ------------------------------------------------------------------ F6


def test_f6_examples_are_deduplicated_on_before():
    occs = [
        Occurrence(
            "Stop using 'I hope this finds you well'.",
            f"c{i}",
            "t",
            "2026-01-01",
            "s",
            "email",
            3,
            [],
            Pair("I hope this finds you well.", f"different whole email {i}"),
        )
        for i in range(3)
    ]
    (c,) = cluster.cluster(occs, "everywhere", "email", 0.5, 5)
    assert len(c.examples) == 1


def test_f6_banned_emoji_must_be_present_before_and_gone_after():
    assert detect.build_pair("Thanks for your order.", "Thanks for your order, see you soon.", "No emojis.") is None
    assert detect.build_pair("Thanks for your order 🙂", "Thanks for your order 🙂 see you", "No emojis.") is None
    p = detect.build_pair("Thanks for your order 🙂", "Thanks for your order.", "No emojis.")
    assert p is not None and "🙂" in p.before and "🙂" not in p.after


@pytest.mark.parametrize(
    "rule,before,after",
    [
        ("No exclamation marks.", "See you soon!", "See you soon."),
        ("No hashtags.", "New loaf today #sourdough", "New loaf today."),
    ],
)
def test_f6_other_no_x_rules_work_the_same_way(rule, before, after):
    assert detect.build_pair(before, after, rule) is not None
    assert detect.build_pair(after, before, rule) is None  # not present before: no example


def test_f6_phrase_ban_pairs_sentence_with_sentence_not_a_whole_email():
    before = "I hope this finds you well. The flour is late. Please send a date."
    after = "Hello. The flour is late, so please send a firm date today. Thanks."
    p = detect.build_pair(before, after, "Stop using 'I hope this finds you well'.")
    assert p is not None and p.before == "I hope this finds you well." and len(p.after) < 40


# ------------------------------------------------------------------ F7


def test_f7_keyboard_interrupt_exits_130_without_a_traceback(tmp_path):
    code = (
        "import sys, tonebank.cli as c\n"
        "def boom(*a, **k): raise KeyboardInterrupt\n"
        "c.cmd_stats = boom\n"
        "sys.argv = ['tonebank', 'stats']\n"
        "sys.exit(c.main())\n"
    )
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=tmp_path, env=SRC_ENV)
    assert r.returncode == 130 and "Traceback" not in r.stderr and "interrupted" in r.stderr.lower()


def test_f7_candidates_file_is_replaced_atomically(tmp_path, monkeypatch):
    cli("harvest", str(EX / "claude-export.zip"), cwd=tmp_path)
    path = tmp_path / "tonebank" / "candidates.md"
    original = path.read_text(encoding="utf-8")
    from tonebank import cli as C
    from tonebank import stamp

    seen = {}
    real = stamp.atomic_write
    monkeypatch.setattr(C, "atomic_write", lambda p, d: (seen.setdefault("p", p), real(p, d))[1])
    monkeypatch.chdir(tmp_path)
    assert C.main(["harvest", str(EX / "claude-export.zip"), "--force"]) == 0
    assert seen["p"] == Path("tonebank") / "candidates.md" or Path(seen["p"]).name == "candidates.md"
    assert path.read_text(encoding="utf-8") == original
    assert not [p for p in path.parent.iterdir() if p.name.endswith(".tmp")]


def test_f7_failed_write_keeps_the_reviewed_file(tmp_path, monkeypatch):
    cli("harvest", str(EX / "claude-export.zip"), cwd=tmp_path)
    path = tmp_path / "tonebank" / "candidates.md"
    tick_all(path)
    reviewed = path.read_text(encoding="utf-8")
    from tonebank import cli as C

    monkeypatch.setattr(os, "replace", lambda *a, **k: (_ for _ in ()).throw(OSError("simulated")))
    monkeypatch.chdir(tmp_path)
    assert C.main(["harvest", str(EX / "claude-export.zip"), "--merge"]) != 0
    assert path.read_text(encoding="utf-8") == reviewed


# ------------------------------------------------------------------ F8


def test_f8_marker_regex_is_linear():
    from tonebank.parsers import _MARKER

    t = time.perf_counter()
    _MARKER.match(" " * 200_000 + "x")
    assert time.perf_counter() - t < 0.5


def test_f8_redact_is_fast_on_hostile_input_and_still_redacts():
    from tonebank.redact import MAX_REDACT_CHARS, redact

    t = time.perf_counter()
    redact("a." * 16_000 + "!")
    redact("a" * 100_000 + "@")
    redact("x@" * 50_000)
    assert time.perf_counter() - t < 2
    assert redact("write to sam@example.com or see www.crumb.co.uk") == "write to [email] or see [url]"
    assert MAX_REDACT_CHARS >= 10_000


def test_f8_a_long_conversation_title_does_not_hang(tmp_path):
    export = tmp_path / "e"
    export.mkdir()
    conv = make_conv("c1", "a." * 30_000, [("human", "hi"), ("assistant", "hello"), ("human", "No, shorter please.")])
    (export / "conversations.json").write_text(json.dumps([conv]), encoding="utf-8")
    t = time.perf_counter()
    r = cli("harvest", str(export), cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    assert time.perf_counter() - t < 10


# ------------------------------------------------------------------ F9


def test_f9_claude_code_dir_given_as_the_parent_of_projects_is_searched(tmp_path):
    claude = tmp_path / ".claude"
    shutil_copy = __import__("shutil").copytree
    shutil_copy(EX / "claude-code", claude / "projects")
    r = cli("harvest", "--claude-code-dir", str(claude), cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    assert "Read 1 conversation" in r.stdout


def test_f9_claude_code_dir_without_sessions_gets_a_specific_message(tmp_path):
    (tmp_path / "empty").mkdir()
    r = cli("harvest", "--claude-code-dir", str(tmp_path / "empty"), cwd=tmp_path)
    assert r.returncode == 2 and "no Claude Code sessions found" in r.stderr and "<project>/*.jsonl" in r.stderr


def test_f9_corrupt_zip_says_so(tmp_path):
    (tmp_path / "x.zip").write_text("hello\n")
    r = cli("harvest", str(tmp_path / "x.zip"), cwd=tmp_path)
    assert r.returncode == 2 and "not a valid zip file" in r.stderr and "Traceback" not in r.stderr


# ------------------------------------------------------------------ F10


def test_f10_readme_says_artifacts_are_ignored():
    limits = (ROOT / "README.md").read_text(encoding="utf-8").split("## Limits", 1)[1]
    assert "artifacts are ignored" in limits


def test_f10_tool_use_block_text_is_not_read_as_the_draft():
    from tonebank.parsers import parse_claude_ai_data

    conv = make_conv(
        "c1", "Artifact chat", [("human", "Write an email"), ("assistant", "Here you go"), ("human", "Shorter")]
    )
    conv["chat_messages"][1]["text"] = ""
    conv["chat_messages"][1]["content"] = [
        {"type": "text", "text": "Here you go"},
        {"type": "tool_use", "name": "artifacts", "input": {"content": "SECRET ARTIFACT BODY"}},
    ]
    (c,), _ = parse_claude_ai_data([conv])
    assert [t.text for t in c.turns] == ["Write an email", "Here you go", "Shorter"]


# ------------------------------------------------------------------ F11


def test_f11_example_zip_is_stored_and_regenerates_identically(tmp_path):
    r = subprocess.run([sys.executable, str(EX / "make_example.py"), str(tmp_path)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert (tmp_path / "claude-export.zip").read_bytes() == (EX / "claude-export.zip").read_bytes()
    with zipfile.ZipFile(EX / "claude-export.zip") as z:
        assert {i.compress_type for i in z.infolist()} == {zipfile.ZIP_STORED}


# ------------------------------------------------------------------ F12


def test_f12_description_words_the_default_scope_as_general_and_drops_private_keywords():
    from tonebank import build as B

    d = B.description_for("everywhere", "email", Config())
    assert "for any business or topic" in d and "everywhere" not in d.lower()
    cfg = parse_config(
        {
            "redact_names": ["Client Name Ltd"],
            "scopes": {"x": {"keywords": ["Client Name Ltd", "sourdough", "me@example.com"]}},
        }
    )
    d = B.description_for("x", "email", cfg)
    assert "Client Name" not in d and "me@example.com" not in d and "sourdough" in d


def test_f12_description_stays_within_the_stricter_200_character_limit():
    from tonebank import build as B

    cfg = parse_config({"scopes": {"x": {"keywords": [f"keyword number {i}" for i in range(60)]}}})
    for task in ("email", "social", "code", "docs", "general"):
        assert 1 <= len(B.description_for("x", task, cfg)) <= 200


def test_f12_readme_says_keywords_are_published_in_the_description():
    assert "written into the skill description" in (ROOT / "README.md").read_text(encoding="utf-8")


# ------------------------------------------------------------------ F13


def test_f13_stats_lists_the_scope_and_task_of_each_repeated_rule(tmp_path):
    cli("harvest", str(EX / "claude-export.zip"), "--config", str(EX / "tonebank.toml"), "--no-promote", cwd=tmp_path)
    r = cli("stats", cwd=tmp_path)
    assert r.returncode == 0
    lines = [ln for ln in r.stdout.splitlines() if "Make it shorter." in ln]
    assert len(lines) >= 2 and all(re.search(r"\[[\w-]+/\w+\]", ln) for ln in lines)
    assert len(set(lines)) == len(lines)


# ------------------------------------------------------------------ claude.ai zips


def test_zip_per_skill_has_the_documented_layout_and_matches_the_skill(tmp_path):
    rep = build(tmp_path, [item("bakery", "email", "Make it shorter."), item("bakery", "social", "No hashtags.")])
    zdir = tmp_path / "out" / "zips"
    assert sorted(p.name for p in zdir.iterdir()) == ["bakery-email-style.zip", "bakery-social-style.zip"]
    for name in rep.skills:
        with zipfile.ZipFile(zdir / f"{name}.zip") as z:
            assert z.namelist() == [f"{name}/SKILL.md"]  # skill folder is the top level
            assert z.testzip() is None
            assert z.read(f"{name}/SKILL.md").decode("utf-8") == skill_path(tmp_path, name).read_text(encoding="utf-8")


def test_zip_bytes_are_deterministic(tmp_path):
    a = build(tmp_path / "a", [item("bakery", "email", "Make it shorter.")])
    b = build(tmp_path / "b", [item("bakery", "email", "Make it shorter.")])
    assert (tmp_path / "a/out/zips/bakery-email-style.zip").read_bytes() == (
        tmp_path / "b/out/zips/bakery-email-style.zip"
    ).read_bytes()
    assert a.written and b.written


def test_zip_is_not_overwritten_when_edited_and_not_written_with_no_zip(tmp_path):
    items = [item("bakery", "email", "Make it shorter.")]
    build(tmp_path, items, zips=False)
    assert not (tmp_path / "out" / "zips").exists()
    build(tmp_path, items)
    z = tmp_path / "out" / "zips" / "bakery-email-style.zip"
    z.write_bytes(b"not our zip")
    rep = build(tmp_path, items)
    assert rep.conflicts == [str(z)] and z.read_bytes() == b"not our zip"


def test_zip_no_zip_flag_on_the_cli(tmp_path):
    cli("harvest", str(EX / "claude-export.zip"), "--config", str(EX / "tonebank.toml"), cwd=tmp_path)
    tick_all(tmp_path / "tonebank" / "candidates.md")
    assert cli("build", "--no-zip", "--config", str(EX / "tonebank.toml"), cwd=tmp_path).returncode == 0
    assert not (tmp_path / "tonebank" / "zips").exists()


def test_zip_second_build_changes_nothing(tmp_path):
    items = [item("bakery", "email", "Make it shorter.")]
    build(tmp_path, items)
    again = build(tmp_path, items)
    assert not again.written and not again.conflicts


# ------------------------------------------------------------------ promotion


def test_promotion_rule_in_two_scopes_moves_to_everywhere():
    occs = []
    for scope, convs in (("bakery", ("c1", "c2")), ("bike-shop", ("c3",))):
        for c in convs:
            occs.append(Occurrence("Make it shorter.", c, "t", "2026-01-01", scope, "email", 3, [], None))
    occs.append(Occurrence("No hashtags.", "c4", "t", "2026-01-01", "bakery", "email", 3, [], None))
    out = cluster.cluster_task(occs, "email", "everywhere", 0.5, 5)
    by = {(c.scope, c.text): c for c in out}
    short = by[("everywhere", "Make it shorter.")]
    assert short.seen == 3 and short.promoted == ["bakery", "bike-shop"]
    assert ("bakery", "No hashtags.") in by  # a single-scope rule stays put
    assert not any(c.text == "Make it shorter." and c.scope != "everywhere" for c in out)


def test_promotion_can_be_switched_off():
    occs = [
        Occurrence("Make it shorter.", c, "t", "2026-01-01", s, "email", 3, [], None)
        for c, s in (("c1", "bakery"), ("c2", "bike-shop"))
    ]
    out = cluster.cluster_task(occs, "email", "everywhere", 0.5, 5, promote=False)
    assert sorted(c.scope for c in out) == ["bakery", "bike-shop"]


def test_promotion_does_not_cross_task_types():
    occs = [
        Occurrence("Make it shorter.", "c1", "t", "2026-01-01", "bakery", "email", 3, [], None),
        Occurrence("Make it shorter.", "c2", "t", "2026-01-01", "bike-shop", "social", 3, [], None),
    ]
    out = cluster.cluster_task(occs[:1], "email", "everywhere", 0.5, 5) + cluster.cluster_task(
        occs[1:], "social", "everywhere", 0.5, 5
    )
    assert sorted((c.scope, c.task) for c in out) == [("bakery", "email"), ("bike-shop", "social")]


def test_promotion_end_to_end_one_everywhere_skill_instead_of_duplicates(tmp_path):
    r = cli("harvest", str(EX / "claude-export.zip"), "--config", str(EX / "tonebank.toml"), cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    path = tmp_path / "tonebank" / "candidates.md"
    text = path.read_text(encoding="utf-8")
    assert "## Scope: everywhere" in text and "promoted from: bakery, bike-shop" in text
    assert text.count("] Make it shorter.") == 1
    tick_all(path)
    assert cli("build", "--config", str(EX / "tonebank.toml"), cwd=tmp_path).returncode == 0
    skill = (tmp_path / "tonebank" / "skills" / "everywhere-email-style" / "SKILL.md").read_text(encoding="utf-8")
    assert "Make it shorter." in skill
    for biz in ("bakery", "bike-shop"):
        assert (
            "Make it shorter." not in (tmp_path / "tonebank" / "skills" / f"{biz}-email-style" / "SKILL.md").read_text()
        )


def test_promotion_no_promote_flag_keeps_per_scope_copies(tmp_path):
    cli("harvest", str(EX / "claude-export.zip"), "--config", str(EX / "tonebank.toml"), "--no-promote", cwd=tmp_path)
    text = (tmp_path / "tonebank" / "candidates.md").read_text(encoding="utf-8")
    assert "promoted from" not in text and text.count("] Make it shorter.") >= 2


def test_promotion_line_survives_a_candidates_file_round_trip():
    it = cand.Item("everywhere", "email", "Make it shorter.", True, "abc12345", 5, 5, "", "bakery, bike-shop")
    items, _ = cand.parse(cand.render([it], {}, ["bakery"]))
    assert items[0].promoted == "bakery, bike-shop" and items[0].checked
