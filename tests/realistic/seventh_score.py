"""Scores skills against seventh_truth.json with regular expressions written before the detector was changed.

Unlike harness.claims(), nothing here knows how tonebank words its rules: a planted rule counts as present when
one of its patterns matches a rule line (a ban list is split into one piece per phrase).
"""

from __future__ import annotations

import json
import re
from pathlib import Path

HERE = Path(__file__).parent
TRUTH = json.loads((HERE / "seventh_truth.json").read_text(encoding="utf-8"))
DEFAULT = "everywhere"


def pieces(line: str) -> list[str]:
    m = re.match(r"Never use these words or phrases: (.*)\.$", line.strip())
    if m:
        return [f"Never use '{p}'." for p in re.findall(r"'([^']+)'", m.group(1))]
    return [line]


def matched(piece: str) -> list[dict]:
    return [it for it in TRUTH["items"] if any(re.search(p, piece) for p in it["patterns"])]


def is_trap(piece: str) -> bool:
    return any(re.search(p, piece) for p in [*TRUTH["traps"], *TRUTH.get("bad_lines", [])])


def valid(skill: str, piece: str) -> bool:
    items = matched(piece)
    if not items or is_trap(piece):
        return False
    for it in items:
        if any(re.search(b, piece) for b in it["bad"]):
            return False
        sc = it["scopes"]
        if skill == DEFAULT:
            if (len(sc) < 2 and "general" not in sc) or it["conflict"]:
                return False
        elif skill not in sc and "general" not in sc:
            return False
    return True


def score(skills: dict[str, list[str]]) -> dict:
    by = {s: [p for r in rules for p in pieces(r)] for s, rules in skills.items()}
    planted = found = 0
    missed: list[tuple[str, str]] = []
    pairs = []
    for it in TRUTH["items"]:
        for scope, n in it["scopes"].items():
            planted += 1
            if scope == "general":
                have = any(re.search(p, x) for lst in by.values() for x in lst for p in it["patterns"])
            else:
                have = any(re.search(p, x) for s in (scope, DEFAULT) for x in by.get(s, []) for p in it["patterns"])
            found += have
            pairs.append((scope, it["id"], n, have))
            if not have:
                missed.append((scope, it["id"]))
    total = correct = 0
    wrong: list[tuple[str, str]] = []
    for s, lst in by.items():
        for p in lst:
            total += 1
            ok = valid(s, p)
            correct += ok
            if not ok:
                wrong.append((s, p))
    multi = [x for x in pairs if x[2] >= 2]
    return {
        "planted": planted,
        "found": found,
        "recall": found / planted,
        "recall_repeated": sum(x[3] for x in multi) / len(multi),
        "claims": total,
        "correct": correct,
        "precision": correct / total if total else 1.0,
        "missed": missed,
        "wrong": wrong,
    }
