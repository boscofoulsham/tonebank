"""Scores skills against rev11_truth.json with regular expressions transcribed from the round-11 reviewer truth table.

Nothing here knows how tonebank words its rules: a planted rule counts as present when one of its patterns
matches a rule line (a ban list is split into one piece per phrase). Rules planted only in chats that match no
business (scope "unscoped") are scored separately: they are never built by default, only reachable by ticking.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

HERE = Path(__file__).parent
TRUTH = json.loads((HERE / "rev11_truth.json").read_text(encoding="utf-8"))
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
    if skill == DEFAULT and any(re.search(p, piece) for p in TRUTH.get("plausible", [])) and not is_trap(piece):
        return True
    items = matched(piece)
    if not items or is_trap(piece):
        return False
    for it in items:
        if any(re.search(b, piece) for b in it["bad"]):
            return False
        sc = it["scopes"]
        configured = [s for s in sc if s != UNSCOPED]
        if skill == DEFAULT:
            if len(configured) < 2 or it["conflict"]:
                return False
        elif skill not in sc:
            return False
    return True


def score(skills: dict[str, list[str]]) -> dict:
    by = {s: [p for r in rules for p in pieces(r)] for s, rules in skills.items()}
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
            have = any(
                re.search(p, x) for s in (scope, DEFAULT, UNSCOPED) for x in by.get(s, []) for p in it["patterns"]
            )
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
        "unscoped_planted": u_planted,
        "unscoped_found": u_found,
        "claims": total,
        "correct": correct,
        "precision": correct / total if total else 1.0,
        "missed": missed,
        "wrong": wrong,
    }
