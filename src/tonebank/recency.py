"""Rules of one skill that contradict each other, and which of them is newer.

A person's rules change: "American spelling" in the spring, "British spelling now" in the autumn. Harvest compares every
candidate of a scope with every other, ticked or not, on every axis it models: a value of one group (spelling, person,
formality, a limit, a greeting, a sign-off, a style) and a word one rule bans while another asks for it. Of two
contradicting rules, the one whose chats all come after every chat of the other is the newer: it is ticked and the
older one is marked superseded and never ticked, however many chats support it. When the chats are interleaved (or
undated) there is no clear order: both are left unticked and listed, with their dates, the newer side marked.
"""

from __future__ import annotations

import re
from itertools import combinations

from .candidates import Item
from .config import UNSCOPED
from .rulekinds import conflict_key, structured_rules
from .termclash import mentions, term_key, term_use


def dispute_key(text: str) -> tuple[str, str] | None:
    """(group, value) when the rule sets a value that another rule of the same group can contradict: spelling,
    person, formality, a limit (words, emojis, exclamation marks, bullets...; "No emojis" is a limit of 0), a
    greeting, a sign-off or a style such as sentence case."""
    if (ck := conflict_key(text)) is not None:
        return ck
    got = structured_rules(text)
    if len(got) == 1 and got[0].group:
        return got[0].group, got[0].value.lower()
    return None


def fold_value(v: str) -> str:
    return " ".join(re.sub(r"[^a-z0-9]+", " ", v.lower()).split())


def dates_of(it: Item) -> str:
    if not it.last:
        return ""
    return it.first if it.first == it.last else f"{it.first} to {it.last}"


def item_label(it: Item, newer: bool = False) -> str:
    seen = "hand-written" if it.seen is None else f"seen in {it.seen} conversation{'s' if it.seen != 1 else ''}"
    when = f", {dates_of(it)}" if it.last else ""
    mark = ", NEWER" if newer else ""
    return f"'{it.text}' ({it.scope}, {it.task}; {seen}{when}{mark}{': ' + it.sources if it.sources else ''})"


def _after(a: Item, b: Item) -> bool:
    """True when every chat of `a` is dated after every chat of `b`."""
    return bool(a.first and b.last and a.first > b.last)


def _word_clash(a: Item, b: Item) -> bool:
    """One rule bans a word that the other asks for."""
    for ban, use in ((a, b), (b, a)):
        banned = term_use(ban.text)[0]
        asked = term_use(use.text)[1]
        for phrase in banned:
            key = term_key(phrase)
            if len(key.strip()) <= 2:
                continue
            if any(mentions(term_key(u), key) for u in asked):
                return True
    return False


def clash_kind(a: Item, b: Item) -> str:
    """ "value" (different values of one group), "word" (one bans what the other asks for) or "" (no clash)."""
    ka, kb = dispute_key(a.text), dispute_key(b.text)
    if ka and kb and ka[1] != "tone" and kb[1] != "tone" and ka[0] == kb[0] and fold_value(ka[1]) != fold_value(kb[1]):
        return "value"
    return "word" if _word_clash(a, b) else ""


def contradicts(a: Item, b: Item) -> bool:
    return bool(clash_kind(a, b))


def _replaces(y: Item, x: Item) -> bool:
    """True when `y` is newer than every chat of `x`, contradicts it and is reliable enough to replace it: a value
    rule always is; a ban or request for a word only when it is high confidence (one stray chat does not turn a
    standing ban around)."""
    if not _after(y, x):
        return False
    kind = clash_kind(x, y)
    return kind == "value" or (kind == "word" and y.confidence == "high")


def resolve(items: list[Item], hold: bool = True) -> tuple[list[str], list[str]]:
    """Apply the recency rule to the items of every business scope, in place.

    Returns (conflicts, superseded): lines for the "Conflicts to resolve" and "Superseded" sections of
    candidates.md. Rules that were pre-ticked and sit in a conflict with no clear order are unticked and marked
    `held` (with `hold`); the newer rule of a clear order is ticked; the older one is marked superseded and
    unticked."""
    conflicts: list[str] = []
    superseded: list[str] = []
    by_scope: dict[str, list[Item]] = {}
    for it in items:
        if it.scope != UNSCOPED and it.text.strip():
            by_scope.setdefault(it.scope, []).append(it)
    for scope_items in by_scope.values():
        live: list[Item] = []
        winner: dict[int, Item] = {}
        # newest first: an item is replaced only by a newer item that is itself still current
        dated = sorted((i for i in scope_items if i.last), key=lambda i: (i.last, i.first), reverse=True)
        order = dated + [i for i in scope_items if not i.last]
        for x in order:
            rep = [y for y in live if _replaces(y, x)]
            if rep:
                winner[id(x)] = max(rep, key=lambda y: (y.last, y.first))
            else:
                live.append(x)
        in_conflict: set[int] = set()
        pairs = [(a, b) for a, b in combinations(live, 2) if contradicts(a, b)]
        for a, b in pairs:
            in_conflict |= {id(a), id(b)}
        for a, b in pairs:
            built_a = a.checked or a.held or a.confidence == "high"
            built_b = b.checked or b.held or b.confidence == "high"
            if not (built_a and built_b) and not ((built_a and _after(b, a)) or (built_b and _after(a, b))):
                continue  # a rule said once, in no clear order, does not unseat a repeated one; build resolves ticks
            newer_a = bool(a.last and b.last and (a.last, a.first) > (b.last, b.first))
            newer_b = bool(a.last and b.last and (b.last, b.first) > (a.last, a.first))
            msg = f"{item_label(a, newer_a)} contradicts {item_label(b, newer_b)}"
            if msg not in conflicts:
                conflicts.append(msg)
            if hold:
                for x in (a, b):
                    if x.checked:
                        x.checked = False
                        x.held = True
        for x in scope_items:
            w = winner.get(id(x))
            if w is None:
                continue
            was_built = x.checked or x.confidence == "high"
            x.superseded = f"on {w.first} by '{w.text}'"
            x.checked = False
            x.held = False
            if hold:
                if id(w) not in in_conflict and not w.checked:
                    w.checked = True
                    w.confidence = "high"
                    w.replaces = f"'{x.text}' ({dates_of(x)})"
                elif id(w) not in in_conflict and w.checked and not w.replaces:
                    w.replaces = f"'{x.text}' ({dates_of(x)})"
            if was_built or w.checked:
                superseded.append(
                    f"'{x.text}' ({scope_label(x)}; {dates_of(x)}) was replaced on {w.first} by '{w.text}' ({dates_of(w)})"
                )
    return conflicts, superseded


def scope_label(it: Item) -> str:
    return f"{it.scope}, {it.task}"
