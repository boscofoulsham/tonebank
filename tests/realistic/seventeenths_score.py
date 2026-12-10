"""Scores skills against seventeenths_truth.json (invented data: one luthier whose rules change and are sometimes taken back).

Nothing here knows how tonebank words its rules: a planted rule counts as present when one of its patterns
matches a rule line (a ban list is split into one piece per phrase). One business, so every skill that gets built is
read as one: a rule counts wherever it is built. A rule in the truth file's "stale" list is an older value that a
newer one replaced; building it is a wrong claim.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

HERE = Path(__file__).parent
TRUTH = json.loads((HERE / "seventeenths_truth.json").read_text(encoding="utf-8"))
DEFAULT = "everywhere"
UNSCOPED = "unscoped"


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
    return not any(re.search(b, piece) for it in items for b in it["bad"])


def score(skills: dict[str, list[str]]) -> dict:
    by = {DEFAULT: [p for rules in skills.values() for r in rules for p in pieces(r)]}
    planted = found = 0
    u_planted = u_found = 0
    missed: list[tuple[str, str]] = []
    pairs = []
    for it in TRUTH["items"]:
        for scope, n in it["scopes"].items():
            if scope == UNSCOPED:
                u_planted += 1
                u_found += any(re.search(p, x) for x in by.get(UNSCOPED, []) for p in it["patterns"])
                continue
            planted += 1
            have = any(re.search(p, x) for s in (scope, DEFAULT) for x in by.get(s, []) for p in it["patterns"])
            found += have
            pairs.append((scope, it["id"], n, have))
            if not have:
                missed.append((scope, it["id"]))
    total = correct = 0
    wrong: list[tuple[str, str]] = []
    for s, lst in by.items():
        for p in lst:
            if any(re.search(i, p) for i in TRUTH.get("ignore", [])):
                continue  # an ambiguous pair the reviewer scored apart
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
        "unscoped_planted": u_planted,
        "unscoped_found": u_found,
        "claims": total,
        "correct": correct,
        "precision": correct / total if total else 1.0,
        "missed": missed,
        "wrong": wrong,
    }
