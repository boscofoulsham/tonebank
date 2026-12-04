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
def term_use(text: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """(forbidden phrases, required phrases) of one rule text."""
    banned: list[str] = []
    used: list[str] = []
    got = structured_rules(text)
    for r in got:
        if r.kind == "ban":
            banned.append(r.value)
        elif r.kind == "opener":
            banned.append(r.value.split(":", 1)[-1])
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
    elif any(r.kind == "greeting" for r in got):
        banned += [q for q in _QUOTED.findall(text.split(", not ", 1)[1])] if ", not " in text else []
    return tuple(dict.fromkeys(banned)), tuple(dict.fromkeys(used))


def ban_list_phrases(text: str) -> list[str]:
    """The phrases in a built ban rule ("Never use these words or phrases: 'a', 'b'.")."""
    if text.startswith("Never use"):
        return _QUOTED.findall(text)
    return []
