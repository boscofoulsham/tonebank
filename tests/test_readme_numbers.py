"""The README's measured figures and quoted output are checked against what the code does now (REVIEW-6, S7 and L3)."""

import re
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent / "realistic"))
import evalset  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")
_ROW = re.compile(r"^\|(?P<cells>.*)\|\s*$", re.M)


def _rows():
    """(set name, scopes, [precision, recall, all-recall, tick-all]) for each measured row of the 7-column tables."""
    out = []
    for table in re.split(r"\n\n", README):
        if "Precision if you tick everything" not in table:
            continue
        for m in _ROW.finditer(table):
            cells = [c.strip() for c in m.group("cells").split("|")]
            tag = re.search(r"`(\w+)_make\.py`", cells[0])
            if tag:
                out.append((tag.group(1), cells[2], cells[3:7]))
    return out


def _cell(d, key="precision"):
    if key == "precision":
        return f"{d['correct']}/{d['claims']} ({d['precision']:.1%})"
    return f"{d['found']}/{d['planted']} ({d['recall']:.1%})"


def test_the_readme_has_measured_rows_for_the_sets_it_names():
    names = {(n, s) for n, s, _ in _rows()}
    assert ("eighth", "corrected") in names and ("eighth", "literal") in names
    assert ("rev8", "corrected") in names and ("rev8", "literal") in names
    assert ("tenth", "corrected") in names and ("tenth", "literal") in names
    assert ("rev9", "corrected") in names and ("rev9", "literal") in names
    assert ("rev10", "corrected") in names and ("twelfth", "literal") in names
    assert ("rev11", "corrected") in names and ("thirteenth", "literal") in names
    assert ("eleventh", "corrected") in names and ("eleventh", "literal") in names
    assert ("rev6", "corrected") in names and ("rev5", "literal") in names
    assert ("ninth", "corrected") in names and ("ninth", "literal") in names
    assert ("rev7", "corrected") in names and ("rev7", "literal") in names
    assert len(names) >= 26


@pytest.mark.parametrize("name,scopes", sorted({(n, s) for n, s, _ in _rows()}))
def test_every_readme_row_is_what_the_code_measures(name, scopes):
    r = evalset.measure(name, literal=(scopes == "literal"))
    want = [_cell(r["pre"]), _cell(r["pre"], "recall"), _cell(r["all"], "recall"), _cell(r["all"])]
    got = next(c for n, s, c in _rows() if (n, s) == (name, scopes))
    assert got == want, (name, scopes)


def test_min_seen_range_in_the_readme_is_the_observed_one():
    sets = {
        "fourth": "fourth",
        "fifth": "fifth",
        "sixth": "sixth",
        "seventh": "seventh",
        "rev4": "review 4",
        "rev5": "review 5",
        "rev6": "review 6",
        "rev7": "review 7",
        "rev8": "review 8",
        "rev9": "review 9",
        "rev10": "review 10",
        "rev11": "review 11",
        "thirteenth": "thirteenth",
        "twelfth": "twelfth",
        "eleventh": "eleventh",
        "ninth": "ninth",
        "tenth": "tenth",
        "eighth": "eighth",
        "fourteenth": "fourteenth",
        "rev12": "review 12",
    }
    seen = []
    for name, label in sets.items():
        v = evalset.measure(name, min_seen=2)["all"]["recall_repeated"]
        seen.append(v)
        assert f"{v:.1%} ({label})" in README, (name, v)
    assert f"The observed range is {min(seen):.1%} to {max(seen):.1%}" in README


def test_readme_makes_no_unsupported_claims():
    low = README.lower()
    assert "100% on all" not in low and "all eight sets" not in low
    assert "between 80% and 95%" not in low and "80-95%" not in low
    assert "they are detected even without corrective wording" not in low  # now qualified to named shapes
    assert "target 75%" not in low and "target 90%" not in low  # the targets are 95 / 70 / 85


def test_readme_harvest_hint_is_the_real_line(tmp_path):
    block = re.search(r"harvest prints.*?```text\n(.*?)\n```", README, re.S) or re.search(
        r"it prints a hint like this.*?```text\n(.*?)\n```", README, re.S
    )
    assert block, "README has no quoted harvest hint"
    work = tmp_path / "x"
    subprocess.run(
        [sys.executable, str(ROOT / "tests/realistic/rev6_make.py"), str(work)], check=True, capture_output=True
    )
    env = {"PYTHONPATH": str(ROOT / "src"), "PATH": "/usr/bin:/bin"}
    r = subprocess.run(
        [
            sys.executable,
            "-m",
            "tonebank",
            "harvest",
            str(next(work.glob("*.zip"))),
            "--claude-code-dir",
            str(work / "cc"),
        ],
        capture_output=True,
        text=True,
        cwd=tmp_path,
        env=env,
    )
    assert r.returncode == 0, r.stderr
    line = next(ln for ln in r.stdout.splitlines() if ln.startswith("Found ") and "likely business" in ln)
    pos = 0
    for chunk in block.group(1).split("..."):
        assert chunk in line[pos:], (chunk, line)
        pos = line.index(chunk, pos) + len(chunk)


def test_the_pre_ticked_recall_cap_the_readme_states_is_what_the_truth_files_say():
    """35 of 52 on the round-7 reviewer set, and 29 of 52 planted in two or more chats on the ninth (63.5% = 33/52)."""
    import json

    r = evalset.measure("rev7")["pre"]
    assert f"{r['found']} of {r['planted']} rules ({r['recall']:.1%})" in README
    assert "35 of 52 rules (67.3%)" in README
    r8 = evalset.measure("rev8")["pre"]
    assert r8["planted"] == 50 and "34 of 50 rules (68.0%)" in README  # the cap
    assert f"the code pre-ticks {r8['found']} of 50 ({r8['recall']:.1%})" in README
    r9 = evalset.measure("rev9", literal=True)["pre"]
    r9c = evalset.measure("rev9")["pre"]
    assert r9["planted"] == 44
    assert (
        f"pre-ticks {r9['found']} of 44 ({r9['recall']:.1%}) on the literal path "
        f"({r9c['found']} of 44, {r9c['recall']:.1%}, with corrected scopes)" in README
    )
    assert "the cap is 35 of 44 (79.5%)" in README
    truth = json.loads((ROOT / "tests/realistic/ninth_truth.json").read_text(encoding="utf-8"))
    pairs = [n for it in truth["items"] for sc, n in it["scopes"].items() if sc != "unscoped"]
    assert len(pairs) == 52 and sum(n >= 2 for n in pairs) == 29
    assert "29 of 52 planted rules were said in two or more chats (55.8%)" in README
    assert "at most 33 of 52 (63.5%)" in README
    assert pytest.approx(0.635, abs=0.001) == (4 + 29) / 52


def test_the_hand_checked_rev8_rules_are_what_the_literal_quickstart_pre_ticks():
    """The 29 rules (30 claims) the README says were hand-checked against the reviewer's TRUTH.md."""
    r = evalset.measure("rev8", literal=True)["pre"]
    assert r["claims"] == r["correct"] and r["claims"] >= 29 and not r["wrong"]


def test_the_hand_checked_rev9_rules_are_what_the_literal_quickstart_pre_ticks():
    """Every pre-ticked rule on the review-9 export is correct by the reviewer's truth file."""
    r = evalset.measure("rev9", literal=True)["pre"]
    assert r["claims"] == r["correct"] and r["claims"] >= 23 and not r["wrong"]


def test_the_hand_checked_rev7_rules_are_what_the_literal_quickstart_pre_ticks():
    """The 32 pre-ticked rules the README says were hand-checked against TRUTH.md; the 32nd is not planted."""
    r = evalset.measure("rev7", literal=True)["pre"]
    assert r["claims"] == 32 and r["correct"] == 31 and r["wrong"] == [("kettle", "Make it shorter.")]
    assert "Of 32 pre-ticked rules (literal path), 31 are planted rules" in README


# ------------------------------------------------------------------ round 10: prose about one export is regenerated


def _everywhere_cell(name):
    rules = evalset.skills_of(name, literal=True).get("everywhere", [])
    return "<br>".join(f"`{r}`" for r in rules)


def _everywhere_rows():
    out = {}
    for m in _ROW.finditer(README):
        cells = [c.strip() for c in m.group("cells").split("|")]
        tag = re.search(r"`(rev\d+)_make\.py`", cells[0])
        if tag and len(cells) == 2:
            out[tag.group(1)] = cells[1]
    return out


@pytest.mark.parametrize("name", ["rev7", "rev8", "rev9", "rev10", "rev11"])
def test_the_readme_lists_what_everywhere_holds_on_each_reviewer_export(name):
    rows = _everywhere_rows()
    assert name in rows, rows
    assert rows[name] == _everywhere_cell(name)


@pytest.mark.parametrize("name", ["rev7", "rev8", "rev9", "rev10", "rev11"])
def test_no_sign_off_greeting_limit_spelling_or_person_reaches_everywhere(name):
    from tonebank.rulekinds import kind_of

    for rule in evalset.skills_of(name, literal=True).get("everywhere", []):
        if rule.startswith("Never use"):
            continue
        assert kind_of(rule)[0] not in ("signoff", "greeting", "opener", "limit", "spelling", "person"), rule


def test_the_readme_has_no_hand_counted_sentences_about_one_export():
    """A sentence like "21 rules in four skills" describes one run of the code and goes stale: regenerate or remove."""
    assert not re.search(r"\b\d+ rules in (?:\w+) skills", README)
    assert "I hand-checked every pre-ticked rule" not in README


def test_single_user_rows_in_the_readme_are_what_the_code_measures():
    rows = []
    for line in README.split("\n"):
        tag = re.search(r"`(\w+s)_make\.py`", line)
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if tag and len(cells) == 6 and cells[2] in ("corrected", "literal"):
            rows.append((tag.group(1), cells[2], cells[3:6]))
    assert {r[0] for r in rows} == {"fourteenths", "rev12s", "fifteenths", "rev13s", "sixteenths"} and len(rows) == 10
    for name, scopes, got in rows:
        r = evalset.measure(name, literal=(scopes == "literal"))
        assert got == [_cell(r["pre"]), _cell(r["pre"], "recall"), _cell(r["all"], "recall")], (name, scopes)


def test_the_take_back_counts_in_the_readme_are_the_ones_the_tests_run():
    import test_round16 as t16
    import test_round17 as t17

    text = (Path(__file__).parent.parent / "README.md").read_text(encoding="utf-8")
    m = re.search(
        r"tested on (\d+) wordings of taking back a ban and (\d+) for the emoji, exclamation, hashtag and word-limit rules"
        r".*? and on (\d+) generic take-backs that name an axis .*? across (\w+) axes",
        text,
    )
    assert m, "the README no longer states how many take-back wordings are tested"
    words = {"ten": 10, "nine": 9, "eleven": 11}
    generic = sum(min(len(ns), 2) for ns, _d in t17.AXIS_NOUNS.values()) * len(t17.TEMPLATES)
    want = (len(t16.LIFTS), sum(len(lifts) for lifts, _d in t16.AXES.values()), generic, len(t17.AXIS_NOUNS))
    got = (int(m.group(1)), int(m.group(2)), int(m.group(3)), words.get(m.group(4), -1))
    assert got == want


def test_the_split_and_first_message_counts_in_the_readme_are_the_ones_the_tests_run():
    import test_round17 as t17

    text = (Path(__file__).parent.parent / "README.md").read_text(encoding="utf-8")
    m = re.search(r"tested on (\d+) split wordings and (\d+) first-message wordings", text)
    assert m
    assert (int(m.group(1)), int(m.group(2))) == (len(t17.SPLIT), len(t17.FIRST))
