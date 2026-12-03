"""Recall and precision of the skills tonebank builds, measured against rules planted in invented exports.

An export generator plants known rules ("ground truth") in invented chats. The pipeline (harvest, tick
every candidate, build) runs on it, and the rule lines of every generated SKILL.md are turned into atomic
claims ("ban:leverage", "signoff:cheers, sam", "limit:words:120", ...) by the independent parser below.

- recall: of the (business, claim) pairs planted, how many appear in that business's skill, or in the
  `everywhere` skill (where a rule corrected in several businesses is promoted to)
- precision: of the claims in the skills, how many are correct. A claim in a business skill is correct if it
  was planted for that business or in an unscoped chat; a claim in the `everywhere` skill is correct if it
  was planted in two or more places; a claim repeated within one skill counts as wrong.
"""

from __future__ import annotations

import re
import subprocess
import sys
import tempfile
from pathlib import Path

from tonebank import candidates as cand
from tonebank.build import build
from tonebank.config import parse_config
from tonebank.harvest import harvest
from tonebank.parsers import load_claude_ai

HERE = Path(__file__).parent
DEFAULT = "everywhere"


def run_pipeline(zip_path: Path, config: dict, workdir: Path, **build_kw) -> dict[str, list[str]]:
    """Harvest, tick everything, build; return {skill name: [rule lines]}."""
    cfg = parse_config(config)
    convs, _ = load_claude_ai(zip_path)
    res = harvest(convs, cfg)
    items = [cand.item_from_candidate(c, checked=True) for c in res.candidates]
    out = workdir / "out"
    build(items, cfg, out, out / "skills", today="2026-12-03", **build_kw)
    skills: dict[str, list[str]] = {}
    for p in sorted((out / "skills").glob("*/SKILL.md")):
        text = p.read_text(encoding="utf-8")
        body = text.split("## Instead of", 1)[0].split("## Source note", 1)[0]
        skills[p.parent.name.removesuffix("-style")] = [m.group(1) for m in re.finditer(r"^\d+\. (.+)$", body, re.M)]
    return skills


def make_export(script: str, workdir: Path) -> Path:
    r = subprocess.run([sys.executable, str(HERE / script), str(workdir)], capture_output=True, text=True, check=True)
    assert r.returncode == 0, r.stderr
    return next(workdir.glob("*.zip"))


# ------------------------------------------------------------------ an independent reader of rule lines


def _ban(p: str) -> str:
    q = p.lower()
    if "hope" in q and "well" in q:
        return "hope-well"
    if "reach out" in q:
        return "reach-out"
    return q


def claims(rule: str) -> list[str]:
    t = rule.strip()
    out: list[str] = []
    if m := re.match(r"Never use these words or phrases: (.*)\.$", t):
        out += ["ban:" + _ban(p) for p in re.findall(r"'([^']+)'", m.group(1))]
    elif m := re.match(r"Never use '(.+)'\.$", t):
        out.append("ban:" + _ban(m.group(1)))
    elif m := re.match(r"Sign off with '(.+)'\.$", t):
        out.append("signoff:" + " ".join(m.group(1).lower().split()))
    elif m := re.match(r"Keep it under (\d+) (\w+?)s?\.$", t):
        out.append(f"limit:{m.group(2)}s:{m.group(1)}")
    elif m := re.match(r"Keep it to (\d+) sentences?\.$", t):
        out.append(f"limit:sentences:{m.group(1)}")
    elif m := re.match(r"Use at most (\d+) (hashtags?|emojis?)\.$", t):
        out.append(f"limit:{m.group(2).rstrip('s')}s:{m.group(1)}")
    elif m := re.match(r"Use (\w+) spelling\.$", t):
        out.append("spelling:" + m.group(1).lower())
    elif m := re.match(r"Write in the (\w+) person(?: (plural|singular) \(.*\))?\.$", t):
        out.append("person:" + m.group(1).lower() + (" " + m.group(2) if m.group(2) else ""))
    elif m := re.match(r"No (emojis|exclamation marks)\.$", t):
        out.append("fmt:" + m.group(1))
    elif m := re.match(r"Open with '(\w+)", t):
        out.append("greeting:" + m.group(1).lower())
    else:
        low = t.lower()
        if re.search(r"more formal|more professional", low):
            out.append("tone:formal")
        elif re.search(r"chatty", low):
            out.append("tone:formal")  # "avoid being too chatty" asks for the more formal register
        elif re.search(r"formal|casual|corporate|stiff|stuffy", low):
            out.append("tone:informal")
        if re.search(r"salesy|flowery|promotional", low):
            out.append("tone:salesy")
        if re.search(r"too long|shorter|wordy|brief|concise", low):
            out.append("tone:short")
        if re.search(r"\bai\b|chattergen|robot", low):
            out.append("tone:ai")
        if re.search(r"like a person|human", low) and "avoid" not in low:
            out.append("tone:human")
        if re.search(r"warm", low):
            out.append("tone:warm")
        if not out:
            out.append("other:" + low)
    return out


def score(skills: dict[str, list[str]], truth: dict[str, set[str]]) -> dict:
    """truth maps a business name (or "general" for unscoped chats) to the set of claims planted in it."""
    by_skill = {name: [c for r in rules for c in claims(r)] for name, rules in skills.items()}
    every = set(by_skill.get(DEFAULT, []))
    anywhere = {c for cl in by_skill.values() for c in cl}
    planted, found, missed = 0, 0, []
    for biz, cl in truth.items():
        for c in sorted(cl):
            planted += 1
            have = c in anywhere if biz == "general" else c in set(by_skill.get(biz, [])) | every
            found += have
            if not have:
                missed.append((biz, c))
    total, correct, wrong = 0, 0, []
    for name, cl in by_skill.items():
        seen: set[str] = set()
        for c in cl:
            total += 1
            if name in (DEFAULT, "unscoped"):
                # since round 7 chats that name no business build their own `unscoped` skill instead of leaking into
                # everywhere; a rule there is right when it was planted in general chats or in two or more businesses
                ok = c in truth.get("general", set()) or sum(c in v for v in truth.values()) >= 2
            else:
                ok = c in truth.get(name, set()) or c in truth.get("general", set())
            ok = ok and c not in seen
            seen.add(c)
            correct += ok
            if not ok:
                wrong.append((name, c))
    return {
        "planted": planted,
        "found": found,
        "recall": found / planted,
        "claims": total,
        "correct": correct,
        "precision": correct / total if total else 1.0,
        "missed": missed,
        "wrong": wrong,
    }


def evaluate(script: str, config: dict, truth: dict[str, set[str]], **build_kw) -> dict:
    with tempfile.TemporaryDirectory() as d:
        d = Path(d)
        z = make_export(script, d / "export")
        skills = run_pipeline(z, config, d, **build_kw)
    r = score(skills, truth)
    r["skills"] = skills
    return r


# ------------------------------------------------------------------ the two datasets

REVIEW3_CONFIG = {
    "default_scope": DEFAULT,
    "redact_names": ["Okafor"],
    "scopes": {
        "roastery": {"keywords": ["Harbour Roasters", "roastery", "coffee"]},
        "lettings": {"keywords": ["Northfield Lettings", "tenant", "landlord", "Lettingsboard"]},
        "studio": {"keywords": ["Pine & Pixel", "website", "web studio"]},
    },
}
_BANS = ["ban:hope-well", "ban:reach-out", "ban:delve", "ban:seamless", "ban:leverage", "ban:elevate"]
REVIEW3_TRUTH = {
    "roastery": {
        "tone:informal", "tone:short", "tone:ai", "tone:salesy", *_BANS, "fmt:emojis", "fmt:exclamation marks",
        "limit:words:120", "limit:hashtags:2", "signoff:cheers, sam", "spelling:british",
    },
    "lettings": {
        "fmt:exclamation marks", "ban:hope-well", "ban:leverage", "ban:seamless", "ban:delve", "ban:elevate",
        "signoff:kind regards, sam [name]", "limit:words:120", "tone:salesy", "tone:short", "tone:ai",
        "spelling:british",
    },
    "studio": {
        "tone:salesy", "tone:informal", "tone:short", "ban:leverage", "ban:hope-well", "ban:delve", "ban:elevate",
        "ban:seamless", "ban:reach-out", "signoff:thanks, sam", "fmt:exclamation marks", "fmt:emojis",
        "limit:hashtags:2", "limit:words:80", "limit:words:120", "limit:sentences:3", "spelling:british",
    },
    "general": {"ban:leverage", "fmt:exclamation marks", "person:first"},
}  # fmt: skip

SECOND_CONFIG = {
    "default_scope": DEFAULT,
    "scopes": {
        "couriers": {"keywords": ["Wheelhouse Couriers", "courier", "riders", "cargo bike"]},
        "tutors": {"keywords": ["Larkspur Tutors", "Larkspur", "tutor", "tutoring", "pupil", "parents", "GCSE"]},
        "kiln": {"keywords": ["Kiln & Co", "ceramics", "mug", "glaze", "kiln", "pottery"]},
    },
}
SECOND_TRUTH = {
    "couriers": {
        "tone:informal", "limit:words:100", "signoff:ride safe, jo", "ban:touch base", "ban:synergy",
        "fmt:exclamation marks", "fmt:emojis", "limit:hashtags:3", "spelling:british", "ban:utilise",
        "ban:circle back", "ban:going forward", "limit:sentences:2", "tone:human",
    },
    "tutors": {
        "tone:formal", "greeting:dear", "signoff:many thanks, priya shah", "ban:journey", "ban:unlock potential",
        "spelling:british", "fmt:emojis", "limit:words:150", "ban:utilise", "ban:circle back", "person:first plural",
        "fmt:exclamation marks", "ban:passionate",
    },
    "kiln": {
        "tone:salesy", "fmt:exclamation marks", "ban:handcrafted", "ban:artisan", "fmt:emojis",
        "limit:hashtags:3", "spelling:british", "tone:short", "signoff:happy throwing, kay", "ban:unfortunately",
        "limit:words:120", "tone:ai", "tone:warm", "limit:bullets:5",
    },
    "general": {"person:first", "spelling:british", "ban:utilise", "ban:circle back"},
}  # fmt: skip
