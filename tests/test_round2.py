"""Regression tests for independent review round 2 (REVIEW-2.md, N1-N12)."""

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from tonebank import build as B
from tonebank import candidates as cand
from tonebank import detect
from tonebank.config import Config, slug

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


def test_n1_ci_no_longer_names_a_skill_the_demo_does_not_make():
    ci = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    assert "bakery-email-style" not in ci


# ------------------------------------------------------------------ N2


# ------------------------------------------------------------------ N3


# ------------------------------------------------------------------ N4


def _built_zip(tmp_path):
    items = [item("bakery", "email", "Make it shorter.")]
    build(tmp_path, items)
    return items, tmp_path / "out" / "zips" / "bakery-email-style.zip"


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


# ------------------------------------------------------------------ N8 / N9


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


@pytest.mark.parametrize(
    "scope,expected",
    [("Café Zoë", "cafe-zoe"), ("Müller & Söhne", "muller-sohne"), ("日本", "scope"), ("Crème brûlée", "creme-brulee")],
)
def test_n12_slug_transliterates_accents(scope, expected):
    assert slug(scope) == expected
