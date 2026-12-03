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
    assert ("rev6", "corrected") in names and ("rev5", "literal") in names
    assert len(names) >= 10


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
        "rev5": "round-5 reviewer",
        "rev6": "round-6 reviewer",
    }
    seen = []
    for name, label in sets.items():
        v = evalset.measure(name, min_seen=2)["all"]["recall_repeated"]
        seen.append(v)
        assert f"{v:.1%} ({label})" in README, (name, v)
    v = evalset.measure("eighth", min_seen=2)["all"]["recall_repeated"]
    seen.append(v)
    assert f"{v:.1%} (eighth, blind)" in README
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
