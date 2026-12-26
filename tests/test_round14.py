"""Regression tests for independent review round 14 (taken-back rules, limits never promoted, one draft check in
harvest and build, whole-word clashes, one-off reasons, freelancer clients, invented test data).

Each test fails on the round-13 code (887342c).
"""

import re
import subprocess
import sys
from pathlib import Path

from test_round12 import _chat

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).parent / "realistic"))

try:  # absent on the code before review 14
    from tonebank.rulekinds import is_lift
except ImportError:  # pragma: no cover
    is_lift = None


# ------------------------------------------------------------------ H1: a rule taken back is a change, not support


def _ban_chats(extra):
    return [
        _chat(1, "2026-03-10", "Never use 'heirloom'."),
        _chat(2, "2026-04-10", "Never use 'heirloom'."),
        *extra,
    ]


# ------------------------------------------------------------------ H3: the test data is described as it is


def test_the_readme_and_changelog_do_not_claim_every_town_is_invented():
    for name in ("README.md", "CHANGELOG.md"):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert "Every street, town" not in text and "every street, town" not in text


# the ranges Ofcom sets aside for use in drama: 0113 496 0xxx and the other 496 area codes, 0191 498 0xxx, 020 7946 0xxx,
# 028 9649 6xxx, 029 2018 0xxx, 01632 960xxx, 03069 990xxx, 07700 900xxx, 08081 570xxx and 0909 879 0xxx
OFCOM_DRAMA = (
    *(f"0{a}4960" for a in ("113", "114", "115", "116", "117", "118", "121", "131", "141", "151", "161")),
    "01914980",
    "02079460",
    "02896496",
    "02920180",
    "01632960",
    "03069990",
    "07700900",
    "08081570",
    "09098790",
)


# the reviewers' lists of variants, where the ending of an example.* host is what is tested
REVIEWER_LISTS = ("tests/review24_variants.py", "tests/fixtures/review25/R-rows.json")


def test_fixture_phone_numbers_and_addresses_are_in_reserved_ranges():
    bad = []
    for f in subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split():
        p = ROOT / f
        if not p.is_file() or p.suffix not in (".py", ".json", ".md", ".txt", ".toml"):
            continue
        text = re.sub(r"sha256=[0-9a-f]+", "sha256=", p.read_text(encoding="utf-8", errors="ignore"))
        for m in re.finditer(r"(?<![\d.])(?!0{6})(?:0\d{3,4}[ ]?\d{3}[ ]?\d{3,4}|07\d{3}[ ]?\d{6})(?![\d.])", text):
            n = m.group(0).replace(" ", "")
            if not n.startswith((*OFCOM_DRAMA, "0123456789")):  # the ten digits in a row are no number
                bad.append((f, m.group(0)))
        for m in re.finditer(r"[\w.+-]+@([\w-]+(?:\.[\w-]+)+)", text):
            dom = m.group(1).lower()
            if (
                dom
                not in (
                    "example.com",
                    "example.org",
                    "users.noreply.github.com",
                    "anthropic.com",
                )
                and not dom.endswith((".example.com", ".example.org"))
                and not (f in REVIEWER_LISTS and re.fullmatch(r"(?:[\w-]+\.)?example\.[a-z.]+", dom))
                and not re.match(r"\d", dom)  # a version or an image size: pkg@1.2.0, icon@2x.png
            ):
                bad.append((f, m.group(0)))
        if "example.co.uk" in text and f != "tests/test_round14.py" and f not in REVIEWER_LISTS:
            bad.append((f, "example.co.uk"))
    assert not bad, bad[:5]


# ------------------------------------------------------------------ M3: a one-off reason is not support


# ------------------------------------------------------------------ L1, L5


def test_the_hint_for_several_names_mentions_the_freelancer_case():
    text = (ROOT / "src" / "tonebank" / "cli.py").read_text(encoding="utf-8")
    assert "freelancer and your rules are the same" in text
