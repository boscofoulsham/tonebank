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
from dataclasses import replace
from itertools import combinations

from .candidates import Item
from .config import UNSCOPED
from .rulekinds import conflict_key, structured_rules
from .termclash import phrase_in, term_key, term_use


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
            if any(phrase_in(u, phrase) for u in asked):
                return True
    return False


def opener_clash(ban_text: str, use_text: str) -> bool:
    """`Never open with 'X'` against a greeting that starts with X, or `Never end with 'X'` against a sign-off that
    starts with X: the same axis as a greeting or a sign-off, said the other way round."""
    for r in structured_rules(ban_text):
        if r.kind != "opener":
            continue
        verb, _, word = r.value.partition(":")
        w = fold_value(word)
        for u in structured_rules(use_text):
            v = fold_value(u.value)
            wanted = "greeting" if verb == "open with" else "signoff"
            if u.kind == wanted and w and (v == w or v.startswith(w + " ")):
                return True
    return False


def limits_stand_apart(a, ta: str, b, tb: str, key: str) -> bool:
    """True when two limits on one axis do not contradict each other because they are about different kinds of
    writing (`ta`, `tb`). A limit is one the user set for everything unless the sentence named a kind of writing
    ("on social posts, at most 3 emojis"; `scoped`). So a clearly newer, reliable limit replaces an older one in every
    section, whichever section it was filed under, unless it is scoped: then the older one stays, in its own section
    (and a general older one stays as the default for the other kinds of writing). When the order is unclear the two
    stand, each in its own section: an email limit and a post limit are usually both meant. Harvest and build ask
    this one question, so they never disagree."""
    if not key.startswith("limit:") or ta == tb:
        return False
    newer = next((n for n, o in ((a, b), (b, a)) if _after(n, o) and reliable(n)), None)
    if newer is not None:
        return bool(newer.scoped)
    # no clear order: an email limit and a post limit both stand; a hashtag or emoji limit filed under "general" is
    # about the same kind of writing as one filed under a section, so the two are a conflict
    return not (key != "limit:words" and "general" in (ta, tb))


def _same_axis_of_one_task(a: Item, b: Item, key: str) -> bool:
    return limits_stand_apart(a, a.task, b, b.task, key)


def clash_kind(a: Item, b: Item) -> str:
    """ "value" (different values of one group), "word" (one bans what the other asks for), "opener" (an opener or
    closing ban against the greeting or sign-off it bans) or "" (no clash)."""
    ka, kb = dispute_key(a.text), dispute_key(b.text)
    if ka and kb and ka[1] != "tone" and kb[1] != "tone" and ka[0] == kb[0] and fold_value(ka[1]) != fold_value(kb[1]):
        return "" if _same_axis_of_one_task(a, b, ka[0]) else "value"
    if opener_clash(a.text, b.text) or opener_clash(b.text, a.text):
        return "opener"
    return "word" if _word_clash(a, b) else ""


def reliable(x) -> bool:
    """Reliable enough to replace an older rule: stated as a standing change ("from now on", "going forward",
    "switched to"), or supported by two or more chats, all of them later than the last chat of the older rule. One
    later mention without such wording is a possible one-off, so it never replaces a rule said before."""
    return bool(getattr(x, "standing", False)) or (x.seen or 0) >= 2


def outranked(old, new) -> bool:
    """A standing change ("from now on", "going forward") is not undone by one later mention that is not standing: a
    single sentence in a later chat may be a one-off, so `old` stays and `new` is not listed against it."""
    return bool(getattr(old, "standing", False) and not getattr(new, "standing", False) and (new.seen or 0) < 2)


def pair_key(scope: str, a, b) -> frozenset:
    """One conflict, whichever way round it is written, whichever kind of writing each rule sits under and however
    many clusters the rule was found in: two rules, said in two clusters each, are one conflict, not four."""
    return frozenset({(scope, a.text.lower()), (scope, b.text.lower())})


def contradicts(a: Item, b: Item) -> bool:
    return bool(clash_kind(a, b))


def _replaces(y: Item, x: Item) -> bool:
    """True when `y` is newer than every chat of `x`, contradicts it and is reliable enough to replace it (see
    `reliable`: a standing change, or two or more chats)."""
    if not _after(y, x) or not reliable(y):
        return False
    return bool(clash_kind(x, y))


def _asked_in_between(a: Item, b: Item, built_a: bool, built_b: bool) -> bool:
    """A word one rule bans and the other asks for, the ask said once between the dates of the repeated ban: the
    user changed their mind in between, or the ask was a one-off. Neither can be told from the other, so the pair
    is listed and held, whichever section each sits in."""
    if built_a == built_b or clash_kind(a, b) != "word":
        return False
    built, other = (a, b) if built_a else (b, a)
    return bool(built.first and other.first and built.first <= other.first and other.last <= built.last)


def resolve(items: list[Item], hold: bool = True) -> tuple[list[str], list[str]]:
    """Apply the recency rule to the items of every business scope, in place.

    Returns (conflicts, superseded): lines for the "Conflicts to resolve" and "Superseded" sections of
    candidates.md. Rules that were pre-ticked and sit in a conflict with no clear order are unticked and marked
    `held` (with `hold`); the newer rule of a clear order is ticked; the older one is marked superseded and
    unticked."""
    conflicts: list[str] = []
    superseded: list[str] = []
    listed: dict[frozenset, dict[str, list[Item]]] = {}  # one conflict per pair of rule texts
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
        pairs = [
            (a, b)
            for a, b in combinations(live, 2)
            if contradicts(a, b) and not (_after(b, a) and outranked(a, b)) and not (_after(a, b) and outranked(b, a))
        ]
        for a, b in pairs:
            in_conflict |= {id(a), id(b)}
        for a, b in pairs:
            built_a = a.checked or a.held or a.confidence == "high"
            built_b = b.checked or b.held or b.confidence == "high"
            if (
                not (built_a and built_b)
                and not ((built_a and _after(b, a)) or (built_b and _after(a, b)))
                and not _asked_in_between(a, b, built_a, built_b)
            ):
                continue  # a rule said once, in no clear order, does not unseat a repeated one; build resolves ticks
            sides = listed.setdefault(pair_key(a.scope, a, b), {})
            sides.setdefault(a.text.lower(), []).append(a)
            sides.setdefault(b.text.lower(), []).append(b)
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
    for sides in listed.values():
        a, b = (_merged(v) for v in sides.values())
        newer_a = bool(a.last and b.last and (a.last, a.first) > (b.last, b.first))
        newer_b = bool(a.last and b.last and (b.last, b.first) > (a.last, a.first))
        conflicts.append(f"{item_label(a, newer_a)} contradicts {item_label(b, newer_b)}")
    return conflicts, superseded


def _merged(group: list[Item]) -> Item:
    """The same rule found in two clusters (reworded, or filed under two kinds of writing) as one line: chats are
    added up and the dates span both."""
    uniq = list({id(i): i for i in group}.values())
    if len(uniq) == 1:
        return uniq[0]
    dated = [i for i in uniq if i.last]
    return replace(
        uniq[0],
        seen=sum(i.seen or 0 for i in uniq) or None,
        first=min((i.first for i in dated), default=""),
        last=max((i.last for i in dated), default=""),
        sources="; ".join(dict.fromkeys(i.sources for i in uniq if i.sources)),
    )


def scope_label(it: Item) -> str:
    return f"{it.scope}, {it.task}"
