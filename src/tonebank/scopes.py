"""Suggest scopes (one per business or brand) from names that recur across conversations, and write them to
tonebank.toml. Nothing here guesses beyond capitalised names: the user reads the suggestion before using it."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .config import Config, slug
from .errors import UserError
from .models import Conversation
from .stamp import atomic_write

# a capitalised word or run of them ("Fernhollow Pottery", "Saffron & Sage")
_NAME = re.compile(r"\b[A-Z][a-z][A-Za-z'-]{2,}(?:[ ]+(?:&[ ]+)?[A-Z][a-z][A-Za-z'-]{2,}){0,2}\b")
# a name after a greeting or title, or alone at the end of a line (a sign-off), is a person, not a business
_PERSON_BEFORE = re.compile(
    r"(?:\b(?:hi|hello|hey|dear|dr|mr|mrs|ms|mx|from|thanks|thank you|best|cheers|regards|love)[,:]?[ ]+|^\s*[-\u2013\u2014@]\s*)$",
    re.I,
)
_SENTENCE_START = re.compile(r"(?:^|[.!?:\n]\s*|[\"'(“]\s*)$")
_COMMON = {
    w.lower()
    for w in [
        "January",
        "February",
        "March",
        "April",
        "May",
        "June",
        "July",
        "August",
        "September",
        "October",
        "November",
        "December",
        "Monday",
        "Tuesday",
        "Wednesday",
        "Thursday",
        "Friday",
        "Saturday",
        "Sunday",
        "Christmas",
        "Thanksgiving",
        "Halloween",
        "Easter",
        "Hello",
        "Dear",
        "Thanks",
        "Thank",
        "Best",
        "Warm",
        "Kind",
        "Regards",
        "Cheers",
        "Sincerely",
        "Please",
        "Sorry",
        "Yes",
        "Also",
        "Here",
        "Hope",
        "Looking",
        "Happy",
        "Welcome",
        "Hannah",
        "English",
        "British",
        "American",
        "Snapboard",
        "Chatterwall",
        "Chirrup",
        "Rungboard",
        "Flickreel",
        "Plainsearch",
        "Huddlechat",
        "Mailnook",
        "Python",
        "Claude",
        "Anthropic",
        "Markdown",
        "Python",
        "Gridcalc",
        "Word",
        "Version",
        "Release",
        "Note",
        "Notes",
        "Update",
        "Reply",
        "Email",
        "Post",
        "Caption",
        "Subject",
        "Title",
        "Intro",
        "Summary",
        "Draft",
        "Option",
        "Section",
        "Everything",
        "Something",
        "Nothing",
        "Anyone",
        "Someone",
        "Everyone",
        "Because",
        "However",
        "Therefore",
        "Meanwhile",
        "Otherwise",
    ]
}
_SUFFIXES = {
    "pottery",
    "studio",
    "studios",
    "vets",
    "veterinary",
    "labs",
    "lab",
    "walks",
    "bakery",
    "catering",
    "cafe",
    "co",
    "company",
    "ltd",
    "limited",
    "inc",
    "group",
    "partners",
    "consulting",
    "design",
    "agency",
    "shop",
    "bikes",
    "cycles",
    "books",
    "florals",
    "flowers",
    "translations",
    "analytics",
    "software",
    "systems",
}
MAX_SHARE = 0.6  # a name in more than this share of the chats is the user's own name or a common word


@dataclass
class ScopeSuggestion:
    name: str
    keywords: list[str]
    conversations: int


def _names(text: str) -> tuple[set[str], set[str]]:
    """(names found, those found in a person-like place)"""
    found: set[str] = set()
    people: set[str] = set()
    for m in _NAME.finditer(text):
        words = m.group(0).split()
        if words[0].lower() in _COMMON:
            continue
        if _SENTENCE_START.search(text[max(0, m.start() - 3) : m.start()]) and len(words) == 1:
            continue  # a lone capitalised word at the start of a sentence is just a sentence
        found.add(m.group(0))
        before = text[max(0, m.start() - 14) : m.start()]
        after = text[m.end() : m.end() + 2]
        if _PERSON_BEFORE.search(before) or after[:1] in ("", "\n") and len(words) == 1:
            people.add(m.group(0))
    return found, people


def suggest_scopes(convs: list[Conversation], cfg: Config | None = None, limit: int = 8) -> list[ScopeSuggestion]:
    """Names that recur in several chats, grouped when they turn up in the same chats."""
    n = len(convs)
    if n < 4:
        return []
    where: dict[str, set[int]] = {}
    person: dict[str, int] = {}
    for i, c in enumerate(convs):
        text = c.title + "\n" + "\n".join(t.text for t in c.turns)
        found, people = _names(text)
        for name in found:
            where.setdefault(name, set()).add(i)
        for name in people:
            person[name] = person.get(name, 0) + 1
    floor = max(3, round(n * 0.05))
    cand = {
        k: v
        for k, v in where.items()
        if floor <= len(v) <= n * MAX_SHARE
        and not (person.get(k, 0) * 2 >= len(v) and k.split()[-1].lower() not in _SUFFIXES)
    }
    # keep the shortest form of a name that is only ever the start of a longer one
    for k in list(cand):
        if any(o != k and o.startswith(k + " ") and len(cand[o]) >= len(cand[k]) * 0.8 for o in cand):
            cand.pop(k)

    def weight(k: str) -> tuple[int, int]:
        return (int(k.split()[-1].lower() in _SUFFIXES), len(cand[k]))

    groups: list[tuple[set[int], list[str]]] = []
    for k in sorted(cand, key=lambda x: (-weight(x)[0], -weight(x)[1], x)):
        ks = cand[k]
        for gs, names in groups:
            related = any(o.startswith(k + " ") or k.startswith(o + " ") for o in names)
            if related or len(ks & gs) / len(ks | gs) >= 0.6:
                gs |= ks
                names.append(k)
                break
        else:
            groups.append((set(ks), [k]))
    taken = set(cfg.scopes) if cfg else set()
    known = {kw.lower() for kws in (cfg.scopes.values() if cfg else []) for kw in kws}
    out: list[ScopeSuggestion] = []
    for gs, names in sorted(groups, key=lambda g: -len(g[0])):
        if any(nm.lower() in known for nm in names):
            continue
        base = names[0].split()[0] if names[0].split()[-1].lower() in _SUFFIXES else names[0]
        name = slug(base.replace("&", " "))
        if name in taken:
            continue
        taken.add(name)
        out.append(ScopeSuggestion(name, names, len(gs)))
        if len(out) >= limit:
            break
    return out


def describe(found: list[ScopeSuggestion], total: int) -> str:
    names = ", ".join(f"{s.keywords[0]} ({s.conversations} chats)" for s in found)
    return f"Found {len(found)} likely business{'es' if len(found) != 1 else ''} in {total} chats: {names}."


def toml_block(found: list[ScopeSuggestion]) -> str:
    lines: list[str] = []
    for s in found:
        kws = ", ".join('"' + k.replace("\\", "\\\\").replace('"', '\\"') + '"' for k in s.keywords)
        lines += [f"[scopes.{s.name}]", f"keywords = [{kws}]", ""]
    return "\n".join(lines)


def write_scopes(path: Path, found: list[ScopeSuggestion]) -> int:
    """Append the suggested scopes to `path` (created if missing). Existing scopes and settings are untouched."""
    if not found:
        raise UserError("no likely businesses found, so nothing to write (add [scopes.<name>] by hand)")
    block = toml_block(found)
    old = path.read_text(encoding="utf-8") if path.is_file() else ""
    sep = "" if not old or old.endswith("\n\n") else ("\n" if old.endswith("\n") else "\n\n")
    atomic_write(path, old + sep + block)
    return len(found)
