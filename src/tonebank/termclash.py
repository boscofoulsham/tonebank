"""Which words a rule forbids and which it asks for, so a ban is never shared where another scope needs the word.

A rule has a polarity towards the terms it quotes: "Never use 'rustic'" forbids one; "Instead of 'homely', write
'rustic'" forbids 'homely' and asks for 'rustic'; a sign-off, a greeting, "Use 'X' ..." ask for what they quote.
`cluster` uses this before promoting a rule to the shared scope, and `build` uses it to warn about the final skills.
"""

from __future__ import annotations

import functools
import re

from .rulekinds import _stem, structured_rules
from .textfold import ascii_letters

_QUOTED = re.compile(r"['\"‘“]([^'\"’”]{2,60})['\"’”]")
_NEGATIVE = re.compile(
    r"\b(?:never|don'?t|do not|dont|avoid|stop|no|not|nobody|without|cut|drop|ban|banned|hate|wrong|bad|cliche|"
    r"isn'?t|aren'?t|won'?t|can'?t|shouldn'?t)\b",
    re.I,
)
_POSITIVE = re.compile(
    r"\b(?:always|use|using|say|saying|write|writing|prefer|call(?:ed)?|sign(?:ed)? off|start(?:ing)? with|open(?:ing)? with|"
    r"begin(?:ning)? with|end(?:ing)? with|instead|keep|include|mention)\b",
    re.I,
)


def term_key(phrase: str) -> str:
    """The words of a phrase in a comparable form: accents folded, lower case, light stemming, space-padded."""
    flat = re.sub(r"[-‐-―_]", " ", ascii_letters(phrase).lower())
    words = [_stem(w) for w in re.findall(r"[a-z0-9]+", flat)]
    return f" {' '.join(words)} " if words else ""


def mentions(haystack: str, term: str) -> bool:
    """True when the words of `term` (a term_key) appear in a row inside `haystack` (a term_key or any text)."""
    if not term.strip():
        return False
    if not haystack.startswith(" "):
        haystack = term_key(haystack)
    return term in haystack


def _words(phrase: str) -> list[str]:
    flat = re.sub(r"[-‐-―_]", " ", ascii_letters(phrase).lower())
    return [
        w[:-1] if len(w) > 3 and w.endswith("s") and not w.endswith("ss") else w for w in re.findall(r"[a-z0-9]+", flat)
    ]


def phrase_in(used: str, banned: str) -> bool:
    """True when the whole words of `banned` appear in a row in `used`. Unlike `mentions` this does not stem, so a
    ban on "buzzing" is not a clash with a sign-off "Buzz soon" (only a plural 's' is ignored)."""
    b, u = _words(banned), _words(used)
    return bool(b) and any(u[i : i + len(b)] == b for i in range(len(u) - len(b) + 1))


@functools.lru_cache(maxsize=65536)
def opener_bans(text: str) -> tuple[tuple[str, str], ...]:
    """(verb, phrase) of every opener or closing ban in a rule text: `Never open with 'Hello'.` and the "not 'Hello'"
    half of `Open with 'Ahoy', not 'Hello'.` ban OPENING with the phrase (or ending with it), not the word: a body
    that says "come and say hello" does not break either."""
    got = structured_rules(text)
    out: list[tuple[str, str]] = []
    for r in got:
        if r.kind == "opener":
            verb, _, word = r.value.partition(":")
            out.append((verb, word))
    if any(r.kind == "greeting" for r in got) and ", not " in text:
        out += [("open with", q) for q in _QUOTED.findall(text.split(", not ", 1)[1])]
    return tuple(dict.fromkeys(out))


def _starts(words: list[str], b: list[str]) -> bool:
    return bool(b) and words[: len(b)] == b


def opens_with(text: str, phrase: str) -> bool:
    """True when `text` begins with the whole words of `phrase` ("Hello Sam," opens with "Hello"; "Say hello" does not)."""
    return _starts(_words(text.lstrip(" \t\n\"'*_#>-")[:200]), _words(phrase))


def closes_with(text: str, phrase: str) -> bool:
    """True when one of the last three lines of `text` begins with `phrase` (a sign-off line: "Best,", "Best, Sam")."""
    lines = [x for x in text.splitlines() if x.strip()][-3:]
    b = _words(phrase)
    return any(_starts(_words(x), b) for x in lines)


def starts_sentence(text: str, phrase: str) -> bool:
    b = _words(phrase)
    return any(_starts(_words(x), b) for x in re.split(r"(?<=[.!?])\s+|\n+", text))


def breaks_opener(verb: str, text: str, phrase: str) -> bool:
    """Does `text` do what the opener ban `verb: phrase` forbids? Only its opening, its closing lines or its sentence
    starts are looked at, never the words in the middle."""
    if verb == "end with":
        return closes_with(text, phrase)
    if verb in ("open with", "start with", "begin with"):
        return opens_with(text, phrase)
    return starts_sentence(text, phrase)


def edges_of(text: str) -> tuple[str, str]:
    """(opening, closing) of a draft: its first 160 characters and its last three lines, as written."""
    flat = text.strip()
    tail = "\n".join([x for x in flat.splitlines() if x.strip()][-3:])
    return flat[:160], tail[-300:]


@functools.lru_cache(maxsize=65536)
def term_use(text: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """(forbidden phrases, required phrases) of one rule text. An opener ban is not a ban on the word (see
    `opener_bans`)."""
    banned: list[str] = []
    used: list[str] = []
    got = structured_rules(text)
    for r in got:
        if r.kind == "ban":
            banned.append(r.value)
        elif r.kind == "replace":
            x, _, y = r.value.partition(">")
            banned.append(x)
            used.append(y)
        elif r.kind in ("signoff", "greeting", "use", "lift"):
            used.append(r.value)
    if not got:
        for q in _QUOTED.findall(text):
            if _NEGATIVE.search(text):
                banned.append(q)
            elif _POSITIVE.search(text):
                used.append(q)
    return tuple(dict.fromkeys(banned)), tuple(dict.fromkeys(used))


def ban_list_phrases(text: str) -> list[str]:
    """The phrases in a built ban rule ("Never use these words or phrases: 'a', 'b'.")."""
    if text.startswith("Never use"):
        return _QUOTED.findall(text)
    return []
