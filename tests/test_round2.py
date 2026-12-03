"""Regression tests for independent review round 2 (REVIEW-2.md, N1-N12)."""

import json
import os
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest
from conftest import make_conv

from tonebank import build as B
from tonebank import candidates as cand
from tonebank import cluster, detect
from tonebank.config import Config, parse_config, slug
from tonebank.models import Occurrence, Pair

ROOT = Path(__file__).resolve().parents[1]
EX = ROOT / "examples"
ENV = {"PYTHONPATH": str(ROOT / "src"), "PYTHONIOENCODING": "utf-8", "PATH": os.environ.get("PATH", "")}


def cli(*args, cwd, env=None):
    return subprocess.run(
        [sys.executable, "-m", "tonebank", *args],
        capture_output=True,
        text=True,
        cwd=cwd,
        env=env or ENV,
        encoding="utf-8",
    )


def item(scope, task, text, checked=True, seen=2, examples=(), promoted=""):
    return cand.Item(scope, task, text, checked, None, seen, seen, "", promoted, list(examples))


def build(tmp_path, items, cfg=None, **kw):
    out = tmp_path / "out"
    kw.setdefault("split_by_task", True)
    return B.build(items, cfg or Config(), out, out / "skills", today="2026-12-03", **kw)


def tick_all(path):
    path.write_text(path.read_text(encoding="utf-8").replace("- [ ]", "- [x]"), encoding="utf-8")


# ------------------------------------------------------------------ N1


def test_n1_every_path_ci_asserts_exists_after_the_demo(tmp_path):
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    wanted = re.findall(r"^\s*test -f (\S+)", ci, re.M)
    assert wanted, "the smoke step should assert on files the demo writes"
    assert cli("demo", cwd=tmp_path).returncode == 0
    for rel in wanted:
        assert (tmp_path / rel).is_file(), f"ci.yml asserts {rel}, which `tonebank demo` does not create"


def test_n1_ci_no_longer_names_a_skill_the_demo_does_not_make():
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "bakery-email-style" not in ci


# ------------------------------------------------------------------ N2


def occ(text, conv, scope="s", task="email"):
    return Occurrence(text, conv, "t", "2026-01-01", scope, task, 3, [], None)


@pytest.mark.parametrize(
    "a,b",
    [
        ('Never use the word "delve".', 'Never use the word "synergy".'),
        ("Never use the word delve.", "Never use the word synergy."),
        ("Sign off with 'Best, Rosa'.", "Sign off with 'Best, Tom'."),
        ("Keep it under 50 words.", "Keep it under 200 words."),
        ("Always address Sam by first name.", "Always address Priya by first name."),
    ],
)
def test_n2_rules_differing_only_in_a_phrase_number_or_name_never_merge(a, b):
    out = cluster.cluster([occ(a, "c1"), occ(b, "c2")], "s", "email", 0.5, 2)
    assert len(out) == 2 and {c.seen for c in out} == {1}


def test_n2_same_phrase_worded_differently_still_merges():
    out = cluster.cluster(
        [
            occ("Never open with 'I hope this finds you well'.", "c1"),
            occ("Stop using 'I hope this finds you well'.", "c2"),
            occ("Don't start with ‘I hope this finds you well’.", "c3"),
        ],
        "s",
        "email",
    )
    assert len(out) == 1 and out[0].seen == 3


def test_n2_distinguishers():
    assert cluster.distinguishers("Make it shorter.") == frozenset()
    assert cluster.distinguishers("Keep it under 50 words.") == {"limit:words:50"}
    assert cluster.distinguishers("Never say 'Circle  back!'") == {"ban:circl back"}
    assert cluster.distinguishers("Sign off with 'Thanks,  Sam'.") == {"signoff:thanks, sam"}


def test_n2_two_banned_words_across_scopes_are_not_promoted_together():
    out = cluster.cluster_task(
        [occ('Never use the word "delve".', "c1", "bakery"), occ('Never use the word "synergy".', "c2", "bike-shop")],
        "email",
        "everywhere",
        0.5,
        2,
    )
    assert sorted((c.scope, c.text) for c in out) == [
        ("bakery", 'Never use the word "delve".'),
        ("bike-shop", 'Never use the word "synergy".'),
    ]


def test_n2_harvest_of_the_reviewers_two_transcripts_gives_two_candidates(tmp_path):
    for name, word in (("a.md", "delve"), ("b.md", "synergy")):
        (tmp_path / name).write_text(
            "User: Write an email to our flour supplier about the delay.\n"
            f"Assistant: Dear partner, I wanted to {word} into the delay on our order.\n"
            f'User: Never use the word "{word}".\n'
            "Assistant: Hi, can we talk about the delay on our order?\n",
            encoding="utf-8",
        )
    r = cli("harvest", "a.md", "b.md", cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    text = (tmp_path / "tonebank" / "candidates.md").read_text(encoding="utf-8")
    assert "delve" in text and "synergy" in text and "grouped into 2 candidate rules" in r.stdout


def test_n2_1400_chats_with_20_different_banned_words(tmp_path):
    words = [f"word{chr(97 + i)}{chr(97 + i)}" for i in range(20)]
    convs = []
    for n in range(1400):
        w = words[n % 20]
        convs.append(
            make_conv(
                f"c{n}",
                f"Chat {n}",
                [
                    ("human", "Write an email to our flour supplier about the delay."),
                    ("assistant", f"Dear partner, we should {w} about the delay on our order."),
                    ("human", f'Never use the word "{w}".'),
                    ("assistant", "Hi, can we talk about the delay on our order?"),
                ],
            )
        )
    export = tmp_path / "e"
    export.mkdir()
    (export / "conversations.json").write_text(json.dumps(convs), encoding="utf-8")
    r = cli("harvest", str(export), "--json", cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    data = json.loads(r.stdout)
    bans = [c for c in data["candidates"] if c["text"].startswith("Never use 'word")]
    assert len(bans) == 20
    assert all(c["seen"] == 70 for c in bans)
    assert {re.search(r"'(\w+)'", c["text"]).group(1) for c in bans} == set(words)


def test_n2_build_does_not_collapse_two_ticked_ban_rules(tmp_path):
    items = [
        item("bakery", "email", 'Never use the word "delve".'),
        item("bakery", "email", 'Never use the word "synergy".'),
    ]
    build(tmp_path, items)
    text = (tmp_path / "out" / "skills" / "bakery-email-style" / "SKILL.md").read_text(encoding="utf-8")
    assert "delve" in text and "synergy" in text


def test_n2_merge_never_carries_a_tick_onto_a_different_ban(tmp_path):
    old = [item("bakery", "email", 'Never use the word "delve".', seen=1)]
    old[0].id = "oldid000"
    new = [item("bakery", "email", 'Never use the word "synergy".', checked=False, seen=1)]
    new[0].id = "newid000"
    merged, matched, _ = cand.merge(old, new, 0.5)
    assert matched == 0
    assert [(i.text, i.checked) for i in merged if i.id == "newid000"] == [('Never use the word "synergy".', False)]


# ------------------------------------------------------------------ N3


def test_n3_merge_after_promotion_keeps_the_tick_and_wording():
    old = [item("bakery", "email", "Make it short and punchy.", seen=3)]
    old[0].id = "old00001"
    new = [item("everywhere", "email", "Make it shorter.", checked=False, seen=5, promoted="bakery, bike-shop")]
    new[0].id = "new00001"
    merged, matched, _ = cand.merge(old, new, 0.5)
    assert matched == 1
    assert [(i.scope, i.text, i.checked) for i in merged] == [("everywhere", "Make it short and punchy.", True)]


def test_n3_end_to_end_merge_after_the_rule_becomes_promoted(tmp_path):
    conv = json.loads((EX / "claude-export" / "conversations.json").read_text(encoding="utf-8"))
    cfg = str(EX / "tonebank.toml")
    bakery_only = [c for c in conv if "Crumb" in json.dumps(c) or "bakery" in json.dumps(c).lower()]
    part = tmp_path / "part"
    part.mkdir()
    (part / "conversations.json").write_text(json.dumps(bakery_only), encoding="utf-8")
    assert cli("harvest", str(part), "--config", cfg, "--no-promote", cwd=tmp_path).returncode == 0
    path = tmp_path / "tonebank" / "candidates.md"
    text = path.read_text(encoding="utf-8")
    assert re.search(r"- \[[ x]\] Make it shorter\.", text)
    path.write_text(re.sub(r"- \[[ x]\] Make it shorter\.", "- [x] Make it short and punchy.", text), encoding="utf-8")
    r = cli("harvest", str(EX / "claude-export"), "--config", cfg, "--merge", cwd=tmp_path)
    assert r.returncode == 0, r.stderr
    merged = path.read_text(encoding="utf-8")
    assert merged.count("Make it short and punchy.") == 1 and "] Make it shorter." not in merged
    assert re.search(r"## Scope: everywhere[\s\S]*- \[x\] Make it short and punchy\.", merged)


# ------------------------------------------------------------------ N4


def _built_zip(tmp_path):
    items = [item("bakery", "email", "Make it shorter.")]
    build(tmp_path, items)
    return items, tmp_path / "out" / "zips" / "bakery-email-style.zip"


def test_n4_zip_with_an_extra_file_is_refused(tmp_path):
    items, z = _built_zip(tmp_path)
    with zipfile.ZipFile(z) as zf:
        files = {n: zf.read(n) for n in zf.namelist()}
    files["bakery-email-style/references/voice.md"] = b"my voice notes"
    with zipfile.ZipFile(z, "w") as zf:
        for n, d in files.items():
            zf.writestr(n, d)
    mine = z.read_bytes()
    rep = build(tmp_path, [*items, item("bakery", "email", "No emojis.")])
    assert rep.conflicts == [str(z)] and z.read_bytes() == mine and not rep.written


def test_n4_zip_with_an_edited_skill_is_refused(tmp_path):
    items, z = _built_zip(tmp_path)
    with zipfile.ZipFile(z, "w") as zf:
        zf.writestr(
            "bakery-email-style/SKILL.md", zipfile.ZipFile(z).read("bakery-email-style/SKILL.md") if False else "edited"
        )
    assert build(tmp_path, [*items, item("bakery", "email", "No emojis.")]).conflicts == [str(z)]


def test_n4_foreign_zip_and_non_zip_are_refused(tmp_path):
    items, z = _built_zip(tmp_path)
    z.write_bytes(b"not a zip")
    assert build(tmp_path, items).conflicts == [str(z)]
    assert B.zip_is_ours_and_unedited(z) is False


def test_n4_our_own_untouched_zip_is_regenerated(tmp_path):
    items, z = _built_zip(tmp_path)
    assert B.zip_is_ours_and_unedited(z) is True
    rep = build(tmp_path, [*items, item("bakery", "email", "No emojis.")])
    assert rep.conflicts == [] and rep.written
    with zipfile.ZipFile(z) as zf:
        assert b"No emojis." in zf.read("bakery-email-style/SKILL.md")


def test_n4_prune_leaves_an_edited_zip(tmp_path):
    items = [item("bakery", "email", "Make it shorter."), item("bakery", "social", "No hashtags.")]
    build(tmp_path, items)
    z = tmp_path / "out" / "zips" / "bakery-social-style.zip"
    with zipfile.ZipFile(z, "a") as zf:
        zf.writestr("bakery-social-style/extra.md", "mine")
    rep = build(tmp_path, items[:1], prune=True)
    assert z.exists() and str(z) not in rep.removed


# ------------------------------------------------------------------ N5


@pytest.mark.parametrize(
    "text", ["see spokeandchain.ie/book", "crumbandco.de", "bikes.dev", "shop.fr/x", "x.eu", "mybakery.ai", "a.com.au"]
)
def test_n5_bare_domains_on_more_tlds_are_redacted(text):
    from tonebank.redact import redact

    assert "[url]" in redact(text)


@pytest.mark.parametrize("text", ["v1.25 is out", "e.g. this", "ok.it fine", "see the 4.5 mm one", "Mr.Smith"])
def test_n5_look_alikes_are_not_redacted(text):
    from tonebank.redact import redact

    assert "[url]" not in redact(text)


def test_n5_readme_states_the_remaining_limit():
    limits = (ROOT / "README.md").read_text(encoding="utf-8").split("## Limits", 1)[1]
    assert "Bare domains" in limits


# ------------------------------------------------------------------ N6


def test_n6_promoted_rules_carry_no_examples_so_none_can_name_a_business(tmp_path):
    cfg = parse_config(
        {"scopes": {"bakery": {"keywords": ["Crumb & Co"]}, "bike-shop": {"keywords": ["Spoke & Chain"]}}}
    )
    ex = [Pair("Hello. Crumb & Co here", "Hi"), Pair("I hope this finds you well.", "Thanks for your order.")]
    build(tmp_path, [item("everywhere", "email", "Make it shorter.", examples=ex, promoted="bakery, bike-shop")], cfg)
    text = (tmp_path / "out" / "skills" / "everywhere-email-style" / "SKILL.md").read_text(encoding="utf-8")
    assert "Crumb & Co" not in text and "I hope this finds you well." not in text  # round 7: no examples at all


def test_n6_single_scope_rules_keep_their_examples(tmp_path):
    cfg = parse_config({"scopes": {"bakery": {"keywords": ["Crumb & Co"]}}})
    build(tmp_path, [item("bakery", "email", "Make it shorter.", examples=[Pair("Crumb & Co here", "Hi")])], cfg)
    assert "Crumb & Co" in (tmp_path / "out" / "skills" / "bakery-email-style" / "SKILL.md").read_text(encoding="utf-8")


def test_n6_demo_everywhere_skill_names_no_business(tmp_path):
    assert cli("demo", cwd=tmp_path).returncode == 0
    text = (tmp_path / "tonebank-demo" / "skills" / "everywhere-style" / "SKILL.md").read_text(encoding="utf-8")
    assert "Crumb" not in text and "Spoke" not in text


# ------------------------------------------------------------------ N7


def test_n7_feature_ban_does_not_pair_with_an_unrelated_sentence():
    before = "Dear customer, we regret the delay on your chainring. We apologise for any inconvenience this may cause!"
    after = "Hi, your chainring is a week late. I'll message you the day it arrives."
    p = detect.build_pair(before, after, "No exclamation marks.")
    assert p is not None and p.before.startswith("Dear customer") and p.after.startswith("Hi, your chainring")


def test_n7_feature_ban_still_pairs_a_rewritten_sentence():
    before = "Hi Sam. Our sourdough is back in stock today!"
    after = "Hi Sam. Our sourdough is back in stock today."
    p = detect.build_pair(before, after, "No exclamation marks.")
    assert p is not None and p.before == "Our sourdough is back in stock today!"


def test_n7_overlapping_examples_are_not_both_shown():
    whole = "Treat yourself this Saturday! Pastries are fresh! #pastries"
    occs = [
        Occurrence("No hashtags.", "c1", "t", "2026-01-01", "s", "social", 3, [], Pair(whole, "Pastries are fresh.")),
        Occurrence(
            "No hashtags.", "c2", "t", "2026-01-01", "s", "social", 3, [], Pair("Pastries are fresh!", "Fresh.")
        ),
    ]
    (c,) = cluster.cluster(occs, "s", "social", 0.5, 5)
    assert len(c.examples) == 1


# ------------------------------------------------------------------ N8 / N9


def test_n8_readme_says_the_default_scope_not_always_everywhere():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    assert "unless you change `default_scope`" in readme


def test_n8_promotion_goes_to_the_configured_default_scope():
    occs = [occ("Make it shorter.", "c1", "bakery"), occ("Make it shorter.", "c2", "bike-shop")]
    (c,) = cluster.cluster_task(occs, "email", "general", 0.5, 2)
    assert c.scope == "general" and c.promoted == ["bakery", "bike-shop"]


def test_n9_polish_never_sends_or_rewrites_rules_that_redaction_would_change():
    from tonebank import polish

    sent, warned = [], []

    def post(payload, key):
        sent.append(json.loads(payload["messages"][0]["content"]))
        return {"content": [{"type": "text", "text": json.dumps(["Be brief."])}]}

    os.environ["ANTHROPIC_API_KEY"] = "k"
    try:
        p = polish.make_polisher("m", warned.append, post, names=["Rosa"])
        out = p("s", ["Always cc rosa@example.com.", "Sign off as Rosa.", "Make it shorter."])
    finally:
        del os.environ["ANTHROPIC_API_KEY"]
    assert sent == [["Make it shorter."]]
    assert out == ["Always cc rosa@example.com.", "Sign off as Rosa.", "Be brief."]
    assert warned and "2 rule(s)" in warned[0]


# ------------------------------------------------------------------ N10 / N11 / N12


def test_n10_dead_code_is_gone():
    from tonebank import stamp

    assert not hasattr(stamp, "is_generated") and not hasattr(cand, "header_comment")
    import inspect

    assert list(inspect.signature(B._diff_lines).parameters) == ["old_skills", "plans"]


def test_n11_stats_uses_singular_and_plural(tmp_path):
    conv = make_conv(
        "c1", "One", [("human", "Write an email"), ("assistant", "Dear Sir, hello"), ("human", "No emojis please")]
    )
    export = tmp_path / "e"
    export.mkdir()
    (export / "conversations.json").write_text(json.dumps([conv]), encoding="utf-8")
    cli("harvest", str(export), cwd=tmp_path)
    out = cli("stats", cwd=tmp_path).stdout
    assert "1 rule," in out and "1 rules" not in out


@pytest.mark.parametrize(
    "scope,expected",
    [("Café Zoë", "cafe-zoe"), ("Müller & Söhne", "muller-sohne"), ("日本", "scope"), ("Crème brûlée", "creme-brulee")],
)
def test_n12_slug_transliterates_accents(scope, expected):
    assert slug(scope) == expected


def test_n12_skill_name_for_accented_scope():
    assert B.skill_name("Café Zoë", "email") == "cafe-zoe-email-style"
