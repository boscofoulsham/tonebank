"""Rule kinds: structured extraction of reusable style rules from one corrective clause.

Most of what people correct is not a tone adjective but a specific, parameterised rule: a banned word,
a sign-off, a word limit, a hashtag cap, a spelling variant. Those are extracted here as structured data
(kind, parameter value, canonical text) so that they can be counted per value, ranked and promoted per
value, and never merged with a rule that has a different value.

Kinds: ban (a word or phrase to avoid), signoff, limit (words, sentences, hashtags, ...), spelling,
person (first/second/third), format (no emojis, no exclamation marks, ...). Everything else is a "free"
rule, handled by the tone patterns in detect.py. Nothing here calls a model.
"""

from __future__ import annotations

import functools
import re
from dataclasses import dataclass

QUOTE_RE = re.compile(
    r"\"([^\"]{2,80})\"|“([^”]{2,80})”|‘([^’]{2,80})’|"
    r"(?<![\w'])'(?=\S)([^']{2,80}?)(?<=\S)'(?!\w)"
)

_WORDVAL = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
    "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16, "seventeen": 17,
    "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
    "seventy": 70, "eighty": 80, "ninety": 90,
}  # fmt: skip
_ONES = "|".join(sorted((w for w, v in _WORDVAL.items() if v < 20), key=len, reverse=True))
_TENS = "|".join(w for w, v in _WORDVAL.items() if v >= 20)
_SMALL = rf"(?:(?:{_TENS})(?:[\s-]+(?:{_ONES}))?|{_ONES})"
# a number: digits, or spelled out up to the hundreds ("two hundred and fifty", "twenty-five", "a hundred")
NUM = rf"(?:\d+|(?:(?:{_ONES}|a)\s+hundred(?:\s+(?:and\s+)?{_SMALL})?|hundred|{_SMALL}))"
_NUM = NUM
_REASON_TAIL = re.compile(
    r",\s+(?:is|it'?s|its|it(?=\s+(?:looks?|sounds?|reads?|feels?|makes?|seems?|comes?|just|always|never|really|doesn|isn|is|was))|this|that|because|since|we|(?:our|my|their|his|her)\s+\w+(?:\s+\w+)?\s+(?:are|is|were|was)|i(?!\s+(?:hate|loathe|can'?t stand|am sick|'?m sick))|they|theyre|thats|hes|shes|youre|she|he|as|so|which|cos|given)\b.*$|"
    r";\s+(?:the|our|my|their|his|her|it|they|this|that|because|since|we|these|those)\b.*$",
    re.I,
)
_FILLER_START = re.compile(
    r"^(?:(?:no|nope|nah)(?=[,.!:;—-])|(?:and|also|plus|but|please|ugh|argh|hmm+|ok|okay|so|now|"
    r"actually|just|yes|yeah|oh|well|right|sorry)\b)[,.!:;\s—-]*",
    re.I,
)
_TAIL_OK = re.compile(
    r"^(?:[\s,;.!]|please|pls|plz|ever|again|at all|anywhere|everywhere|thanks|thank you|always|whatsoever|from now on|"
    r"either|too|remember|here|for me|generally|in general|altogether|completely|entirely|for good|anymore|any more|"
    r"in future|going forward)*$",
    re.I,
)
# "no emojis on our Snapboard", "no contractions in client emails": a rule about where, kept in the wording
_WHERE = re.compile(
    r"^(?P<q>\s+(?:in|on|for|across)\s+(?:(?:my|our|the|any|all|every|each|your|these|those|client|clients|customer|customers|"
    r"business|work)\s+){0,3}(?P<w>[A-Za-z][\w'-]*(?:\s+[A-Za-z][\w'-]*){0,3}?))(?P<t>(?:[\s,;.!]|please|pls|always|ever|"
    r"generally|thanks)*)$",
    re.I,
)
_WHERE_GENERIC = re.compile(
    r"^(?:in|on|for|across)\s+(?:any|all|every|each|my|our)\s+(?:emails?|messages?|posts?|replies|drafts?|writing|text|copy)$",
    re.I,
)


@dataclass(frozen=True)
class Structured:
    kind: str  # ban | signoff | limit | spelling | person | format
    group: str  # parameter group: rules in one group with different values never merge; only one is built
    text: str  # canonical rule text
    value: str  # the parameter: the phrase, the sign-off line, the number, ...
    sure: bool = True  # False when the shape was only probably a rule (a bare "no X", a negated opener, ...)


def _num(tok: str) -> int:
    """The value of a number written in digits or in words ("two hundred and fifty")."""
    t = tok.lower().replace("-", " ")
    if t.isdigit():
        return int(t)
    val = 0
    for w in t.split():
        if w == "a":
            val = 1
        elif w == "hundred":
            val = (val or 1) * 100
        elif w in _WORDVAL:
            val += _WORDVAL[w]
    return val


def strip_fillers(s: str) -> str:
    for _ in range(5):
        t = _FILLER_START.sub("", s)
        if t == s:
            break
        s = t
    return s.strip()


# ---------------------------------------------------------------- one-off and suspended rules

# "You don't need to keep it under 100 words this time", "not Hiya for this one", "no need to apologise",
# "don't stop using bullet points": the user is suspending a rule, making an exception or confirming one, not
# stating a standing rule. Such a sentence is never a rule and never counts as support for one.
_SUSPEND = re.compile(
    r"\b(?:(?:don'?t|do not|doesn'?t|does not|needn'?t|need not)\s+(?:need|have|got)\s+to\b|needn'?t\b|need not\b|"
    r"no\s+need\s+(?:to|for)\b|not\s+(?:necessary|needed|required)\b|"
    r"(?:don'?t|do not|never)\s+(?:stop|quit|avoid)\s+(?:using|saying|writing|including|doing|putting)\b|"
    r"this\s+time\b|(?:just\s+)?this\s+once\b|for\s+this\s+one\b|this\s+one\s+only\b|in\s+this\s+one\b|"
    r"(?:just|only)\s+(?:here|for\s+this)\b|"
    r"this\s+one(?:'s|\u2019s|\s+is)\s+for\b|(?:just|only)\s+for\s+(?:this|that)\b|"
    r"for\s+(?:this|that)\s+(?:one|client|customer|publisher|order|job|project|commission|guest)\b|"
    r"for\s+(?:this|that)\s+(?:email|message|post|reply|draft|chat|conversation|caption|letter)\b|"
    r"in\s+this\s+(?:email|message|post|reply|draft|caption|letter)\b|"
    r"(?:on|for)\s+this\s+(?:one|piece|page|newsletter|article|bit|section|occasion|time)\b|"
    # "Use 'I' here, it's a personal note to my sister": the reason names the piece or its reader, so it is a one-off
    r"\bhere\s*[,;]\s*(?:it'?s|this|that'?s|it\s+is|because|as|since)\b|"
    r"^\W*(?:use|keep|write|say|put|make|go|be|open|sign|skip|leave|add|no|drop|lose|cut)\b[^.!?]*\bhere\s*[.!]*$|"
    r"[,;:\-]\s*(?:because\s+)?(?:it'?s|it\s+is|this\s+is|that'?s|this'?ll\s+be|it'?ll\s+be|it\s+will\s+be|this\s+will\s+be)\s+"
    r"(?:going\s+(?:out|to|into|on)\b|"
    r"(?:an?|my)\s+(?:\w+\s+){0,2}?(?:note|card|text|letter|message|dm|toast|speech|email|e-mail|reply|post|invite|invitation|"
    r"review|reference)\s+(?:to|for)\s+(?:my|a|an)\s+\w+|"
    r"(?:just\s+)?for\s+(?:my|a)\s+(?:mum|mom|dad|sister|brother|friend|wife|husband|partner|boss|landlord|gran|nan)\b))",
    re.I,
)


def suspends(sentence: str) -> bool:
    """True if the sentence suspends a rule or applies only here ("this time", "for this one only", "you don't need
    to ...", "no need to ...", "don't stop using ..."). Quoted phrases are ignored."""
    return _SUSPEND.search(QUOTE_RE.sub(" ", sentence)) is not None


_TAIL_FILLER_WORDS = (
    r"always|please|pls|plz|ok|okay|yeah|yep|every\s+time|each\s+time|from\s+now\s+on|as\s+always|like\s+always|"
    r"as\s+usual|anyway|remember"
)
_FILLER_TAIL = re.compile(rf"(?:[\s,;]+(?:{_TAIL_FILLER_WORDS}))+\s*[.!]*$", re.I)
_FILLER_TAIL_THANKS = re.compile(rf"(?:[\s,;]+(?:{_TAIL_FILLER_WORDS}|thanks|thank\s+you|thx))+\s*[.!]*$", re.I)


def strip_filler_tail(value: str, thanks: bool = True) -> str:
    """Drop trailing filler from a value that was not quoted: "Hello lovelies always" -> "Hello lovelies".
    `thanks` is False for sign-offs, where "Many thanks" is the value."""
    out = (_FILLER_TAIL_THANKS if thanks else _FILLER_TAIL).sub("", value.strip()).strip(" ,;")
    return out or value.strip()


_COUNTABLE = re.compile(
    r"\b(?P<u>hashtags?|emojis?|emoticons?|exclamation\s+(?:marks?|points?)|exclamations|bullet\s+points?|bullets?|"
    r"words?|sentences?|lines?|paragraphs?|characters?|links?|headings?)\b",
    re.I,
)


def countable_in(text: str) -> str:
    """The last countable thing named in `text` ("too many hashtags" -> "hashtags"), or ""."""
    hits = list(_COUNTABLE.finditer(text))
    return hits[-1].group("u").lower() if hits else ""


def _edit_distance(a: str, b: str) -> int:
    """Optimal-string-alignment distance: insert, delete, substitute or swap two neighbours = 1."""
    d = [[0] * (len(b) + 1) for _ in range(len(a) + 1)]
    for i in range(len(a) + 1):
        d[i][0] = i
    for j in range(len(b) + 1):
        d[0][j] = j
    for i in range(1, len(a) + 1):
        for j in range(1, len(b) + 1):
            c = 0 if a[i - 1] == b[j - 1] else 1
            d[i][j] = min(d[i - 1][j] + 1, d[i][j - 1] + 1, d[i - 1][j - 1] + c)
            if i > 1 and j > 1 and a[i - 1] == b[j - 2] and a[i - 2] == b[j - 1]:
                d[i][j] = min(d[i][j], d[i - 2][j - 2] + 1)
    return d[len(a)][len(b)]


def draft_spelling(phrase: str, draft: str) -> str:
    """A banned word typed with a typo ("obssessed") is the draft's own word ("obsessed") when the draft has one
    within edit distance 1 or 2. A phrase that already occurs in the draft, or has no close match, is unchanged."""
    if not draft or len(phrase) < 5 or _in_text(phrase, draft):
        return phrase
    if " " in phrase.strip():
        return _draft_phrase_spelling(phrase, draft)
    low = phrase.lower()
    best: tuple[int, str] | None = None
    tie = False
    for w in dict.fromkeys(re.findall(r"[A-Za-zÀ-ɏ][A-Za-zÀ-ɏ'-]{4,}", draft)):
        lw = w.lower()
        if lw == low or abs(len(lw) - len(low)) > 2 or ban_key(lw) == ban_key(low):
            continue  # the same word, or an inflection of it ("leverage", "leveraged"): not a typo
        dist = _edit_distance(low, lw)
        if 1 <= dist <= (1 if len(low) < 7 else 2):
            if best is None or dist < best[0]:
                best, tie = (dist, lw), False
            elif dist == best[0] and lw != best[1]:
                tie = True
    return best[1] if best and not tie else phrase


def _draft_phrase_spelling(phrase: str, draft: str) -> str:
    """ "witout further ado" for the draft's "Without further ado": the run of the draft's words that matches the
    phrase word for word, each within a typo or two and at least one different, when there is exactly one."""
    want = phrase.lower().split()
    if not 2 <= len(want) <= 5:
        return phrase
    words = re.findall(r"[A-Za-zÀ-ɏ][A-Za-zÀ-ɏ'-]*", draft)
    found: set[str] = set()
    for i in range(len(words) - len(want) + 1):
        window = [w.lower() for w in words[i : i + len(want)]]
        dists = [_edit_distance(a, b) if a != b else 0 for a, b in zip(want, window, strict=True)]
        if (
            0 < sum(dists) <= 2
            and all(d <= (1 if len(a) < 5 else 2) for d, a in zip(dists, want, strict=True))
            and all(d == 0 or len(a) >= 4 for d, a in zip(dists, want, strict=True))
        ):
            found.add(" ".join(window))
    return found.pop() if len(found) == 1 else phrase


# ---------------------------------------------------------------- banned words and phrases

_BAN_HEAD = re.compile(
    r"\b(?:don'?t|do not|dont|never|stop|avoid|no|drop|cut|lose|skip|ditch|remove|delete|again with|"
    r"enough with|enough of|again with|not keen on|ban|scrap|hate|hating|(?:i'?d\s+)?rather you (?:didn'?t|did not|wouldn'?t)|can'?t stand|cannot stand|sick of|tired of|loathe|"
    r"(?:can|could|shall|should)\s+(?:we|you)\s+(?:please\s+)?(?:not|stop)|let'?s\s+not|never\s+again|no\s+more)\b",
    re.I,
)
_REPLACE = re.compile(r"\b(?:instead of|rather than|instead|change|replace|swap|switch)\b|\bnot\s+['\"‘“]", re.I)
_ALIASES: list[tuple[re.Pattern[str], str, str]] = [
    (
        re.compile(
            r"\bhope (?:this|that|you)(?: (?:email|message|note))?(?: finds? you| (?:are|is))? well\b|"
            r"\bhope you(?:'re| are)(?: doing)? well\b|\bhope you are well\b|\bhope-you'?re-well\b",
            re.I,
        ),
        "hope-well",
        "I hope this email finds you well",
    ),
    (
        re.compile(
            r"\b(?:i )?(?:just )?(?:wanted|want|writing|reaching|am reaching|am writing) to reach out\b|\breach(?:ing)? out\b",
            re.I,
        ),
        "reach-out",
        "I wanted to reach out",
    ),
]
_ALIAS_HINT = re.compile(r"hope[- ]you|hope this|reach(?:ing)? out", re.I)
_OPENER = re.compile(
    r"\b(?:open(?:ing)?|start(?:ing)?|begin(?:ning)?|lead(?:ing)?|end(?:ing)?|finish(?:ing)?|close|closing)\s+"
    r"(?:(?:your|the|any)\s+)?(?:emails?\s+|messages?\s+|replies\s+|it\s+|them\s+|posts?\s+)?with\s+(?P<p>.+)$",
    re.I,
)
_WORD_STOP = (
    r"(?:and|or|but|because|it|its|is|are|was|please|pls|thanks|we|i|again|ever|in|on|at|for|with|to|when|from|"
    r"anymore|anywhere|everywhere|always|ok|okay|period|comma|stop)"
)
_WORD_OF = re.compile(
    r"\b(?:the\s+)?(?:words?|phrases?|terms?)\s+(?P<p>[A-Za-z][\w'-]*(?:\s+(?!"
    + _WORD_STOP
    + r"\b)[A-Za-z][\w'-]*){0,2})\b",
    re.I,
)
_SAY_UNQUOTED = re.compile(
    r"\b(?:(?:can'?t stand|cannot stand|sick of|tired of|loathe)(?:\s+the\s+(?:words?|phrases?))?|"
    r"(?:(?:can|could|shall|should)\s+(?:we|you)\s+(?:please\s+)?(?:not|stop)|let'?s\s+not)\s+(?:ever\s+)?(?:say|saying|use|using|write|writing)|"
    r"(?:don'?t|do not|dont|never|stop|avoid|quit)\s+(?:ever\s+)?(?:say|saying|use|using|write|writing|type|typing|call(?:ing)?\s+(?:us|it|them|this|that)|describe us as|describe it as)|"
    r"(?:stop|quit|enough)\s+with|again\s+with|enough\s+of)\s+"
    r"(?P<p>.+)$",
    re.I,
)
_DROP_UNQUOTED = re.compile(
    r"^(?:(?:please|just|and|also|ok|okay)\s+)*(?:i'?d\s+)?(?:drop|ditch|scrap|lose|skip|cut|remove|delete|ban)\s+"
    r"(?P<p>(?!(?:the|a|an|this|that|it|them|my|your|our|any|all|some)\b).+)$",
    re.I,
)
_NOT_BARE = re.compile(
    r"^(?:(?:i|we)\s+(?:said|did say),?\s+)?(?:not|no)\s+(?P<p>[A-Za-z][\w'-]*(?:\s+[A-Za-z][\w'-]*){0,2})\s*[.!]*$",
    re.I,
)
_AVOID_LIST = re.compile(r"^(?:(?:please|just|and|also|ok|okay)\s+)*avoid\s+(?P<p>.+)$", re.I)
_QUOTED_NO = re.compile(
    r"^(?:(?:and|also|plus|ugh|ok|okay|but)\s+)*(?:\"([^\"]{2,40})\"|“([^”]{2,40})”|‘([^’]{2,40})’|"
    r"(?<![\w'])'([^']{2,40})'(?!\w))\s*,?\s*(?:no|nope|never|banned|no way|not allowed)\s*[.!]*$",
    re.I,
)
_DISLIKE = re.compile(
    r"\b(?:i|we)\s+(?:really\s+)?(?:do not|don'?t|dislike|hate|loathe|can'?t stand)\s+(?:like\s+)?(?:it|that|this|them)\b",
    re.I,
)
_NOT_PHRASE_START = re.compile(r"^(?:a|an|the|your|my|our|some|any|more|less|too|so|being|sounding)\b", re.I)


_INTERJ = re.compile(
    r"(?:\s+(?:omg|lol|lmao|haha|ugh|argh|pls|plz|please|thanks|tbh|honestly|seriously|ffs|ok|okay|ever|again))+$", re.I
)


_DICTATED_END = re.compile(
    r"(?:\s+(?:period|full\s+stop|comma|new\s+line|new\s+paragraph|exclamation\s+(?:mark|point)|question\s+mark))+(?=['\"’”]*[.!]*\s*$)",
    re.I,
)
_DICTATED_MID = re.compile(r"\s+comma\s+(?=[a-z])", re.I)


def undictate(v: str) -> str:
    """Spoken punctuation left in a value ("Bright days comma the crew period"): "Bright days, the crew"."""
    v = _DICTATED_END.sub("", " ".join(v.split()))
    return _DICTATED_MID.sub(", ", v)


def clean_phrase(p: str) -> str:
    p = " ".join(p.split()).strip(" \t'\"‘’“”")
    p = p.rstrip(".,;:!?").strip(" '\"‘’“”")
    return _INTERJ.sub("", p).strip(" ,'\"‘’“”")


def ban_key(phrase: str) -> str:
    """Identity of a banned phrase: lower-case words, with known near-synonyms folded together."""
    flat = re.sub(r"[-‐-―]", " ", phrase.lower())
    for pat, family, _ in _ALIASES:
        if pat.search(flat):
            return f"~{family}"
    return " ".join(_stem(w) for w in re.findall(r"[a-z0-9À-ɏ]+", flat))


@functools.lru_cache(maxsize=262144)
def _stem(w: str) -> str:
    """Light normalisation so that 'circle back' and 'circling back' are one ban: no real stemmer."""
    for suf in ("ing", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 4 and not w.endswith("ss"):
            w = w[: -len(suf)]
            break
    return w[:-1] if w.endswith("e") and len(w) > 4 else w


_PHRASE_TAIL = re.compile(r"(?<=\w)\s+(?:either|too|as well|also)$", re.I)


def ban_rule(phrase: str) -> str:
    """ "Don't use the word synergise either." bans 'synergise': a trailing "either" is not part of the phrase."""
    cleaned = clean_phrase(phrase)
    return f"Never use '{_PHRASE_TAIL.sub('', cleaned) if len(cleaned.split()) > 1 else cleaned}'."


_BAN_TEXT = re.compile(r"^Never use '(.+)'\.$")


def parse_ban(text: str) -> str | None:
    m = _BAN_TEXT.match(text.strip())
    return m.group(1) if m else None


_BANNED_LIST = re.compile(
    r"\b(?:banned|forbidden|blacklisted|prohibited)\s+(?:words?|phrases?|terms?)\s*[:=-]\s*(?P<l>.+)$|"
    r"\b(?:words?|phrases?)\s+(?:i|we)\s+(?:hate|dislike|can'?t stand|can'?t bear|don'?t like|never want(?: to see)?)\s*[:=-]\s*(?P<m>.+)$",
    re.I,
)
_STOP_FIRST = re.compile(
    r"^(?:a|an|the|this|that|these|those|my|your|our|any|too|so|more|less|it|them|him|her|us|me|you|i|we|they|"
    r"same|much|many|every|each|all|some|not|just|only|one|for|with|to|of|in|on|at|by|is|are|was|be|"
    r"nobody|everyone|everybody)\b(?![-\u2010-\u2015]\w)",  # "one-of-a-kind" is a word, "one of" is not
    re.I,
)
_STOP_ITEM = re.compile(
    r"^(?:worr(?:y|ies)|problem|changes?|need|thanks|rush|idea|way|more|less|better|worse|good|bad|"
    r"contractions|slang|passive|passive voice)$",
    re.I,
)


_LIST_END = re.compile(r",?\s+(?:or|and|nor)\s+[A-Za-z][A-Za-z'-]*(?:\s+[A-Za-z][A-Za-z'-]*){0,2}\s*[.!]*$", re.I)


_IDIOMS = frozenset(
    {
        "bells and whistles", "bread and butter", "bits and bobs", "bits and pieces", "hustle and bustle",
        "nuts and bolts", "odds and ends", "plug and play", "rock and roll", "salt and pepper", "spick and span",
        "tried and tested", "rough and ready", "safe and sound", "short and sweet", "wear and tear",
    }
)  # fmt: skip


def _list_parts(body: str, prev: str | None) -> list[str]:
    """The items of a bare list: split on commas and on "or"/"nor"; an "X and Y" piece stays whole when the draft that
    was corrected holds the whole phrase, or it is a well-known idiom ("plug and play" at the end of a comma list)."""
    parts: list[str] = []
    for piece in re.split(r",\s*(?:and\s+|or\s+)?|\s+(?:or|nor)\s+", body):
        m = re.fullmatch(r"\s*(\S[^,]*?)\s+and\s+([^,]*\S)\s*", piece)
        if m and not re.search(r"\band\b", m.group(1) + " " + m.group(2)):
            whole = clean_phrase(piece)
            known = " ".join(whole.lower().split()) in _IDIOMS
            listed = bool(prev) and re.search(rf",\s*{re.escape(whole)}\b", prev, re.I) is not None  # "a, b and c"
            if whole and len(whole.split()) <= 4 and ((prev and _in_text(whole, prev) and not listed) or known):
                parts.append(piece)
                continue
        parts.extend(re.split(r"\s+and\s+", piece))
    return parts


def _items(body: str, prev: str | None = None) -> list[str] | None:
    """Split a bare list ("touch base and synergy") into phrases, or None if any item looks like a clause."""
    quoted = [clean_phrase(next(g for g in q.groups() if g)) for q in QUOTE_RE.finditer(body)]
    if quoted:
        return [p for p in quoted if p and len(p.split()) <= 8]
    body = re.split(r"\s+[-–—]\s+", body)[0]
    body = re.split(
        r"[.!?;]|,\s+(?:i|we|it|that|they|those|these|nobody|everyone|she|he|because)\b|"
        r"\s+(?:its|it's|thats|that's|theyre|they're|hes|shes|because|since)\s+",
        body,
    )[0]
    body = re.sub(r",\s*(?:ever|please|again|at all|ok)\b", "", body, flags=re.I)
    body = re.sub(
        r"\s+(?:here|anywhere|everywhere|again|ever|please|pls|plz|any ?more|at all|like always|as always|always|"
        r"as usual|ok|okay|yeah|either|too|remember|for me|for us|for good|for ever|forever|altogether|entirely|"
        r"completely|from now on)\b.*$",
        "",
        body,
        flags=re.I,
    )
    out: list[str] = []
    idiom = re.fullmatch(r"\s*(\S[^,]*?)\s+(and|or|nor)\s+([^,]*\S)\s*", body)
    if idiom and "," not in body and not re.search(r"\b(?:and|or|nor)\b", idiom.group(1) + " " + idiom.group(3)):
        # "bells and whistles", "rock and roll": an unquoted phrase is not split on "and"/"or" (only a list with commas
        # is). It is split only when the draft that was corrected is known and does not hold the whole phrase.
        whole = clean_phrase(body)
        split_it = bool(prev) and not _in_text(whole, prev)
        if whole and len(whole.split()) <= 4 and not split_it and re.fullmatch(r"[A-Za-z][A-Za-z' -]*", whole):
            return [whole]
    for part in _list_parts(body, prev):
        p = clean_phrase(part)
        p = re.sub(r"^(?:the\s+)?(?:words?|phrases?|terms?)\s+", "", p, flags=re.I)
        if not p or len(p.split()) > 4 or _STOP_FIRST.match(p) or _STOP_ITEM.match(p) or re.search(r"\d", p):
            return None
        if not re.fullmatch(r"[A-Za-z][A-Za-z' -]*", p):
            return None
        out.append(p)
    return out or None


def _ban_list(s: str) -> list[str]:
    m = _BANNED_LIST.search(s)
    if not m:
        return []
    got = _items(m.group("l") or m.group("m"))
    return got or []


_POSTFIX = re.compile(
    r"^(?P<subj>.+?)[,\s]+(?:is|are|'s|'re)\s+(?:now\s+|all\s+|both\s+)?(?:banned|off[- ]limits|not allowed|forbidden|"
    r"prohibited|a no[- ]no|verboten|out)\b(?:\s+(?:words?|phrases?|terms?))?(?:\s+(?:for me|for us|here|now|"
    r"everywhere|remember|please))*\b",
    re.I,
)
_PREFIX_BAN = re.compile(r"^(?:ban|banning)\s+(?P<subj>.+)$", re.I)


_LIST_THOSE = re.compile(
    r"^(?:drop|cut|lose|skip|ditch|remove|delete|no|never use|never say|stop using|stop saying|avoid)\s+(?P<subj>.+?)[,;]\s+"
    r"(?:those|these|they)\s+(?:are|'re)\b.*$",
    re.I,
)


def _postfix_bans(s: str, prev: str = "") -> list[str]:
    m = _LIST_THOSE.match(s) or _POSTFIX.match(s) or _PREFIX_BAN.match(s)
    if not m:
        return []
    subj = strip_fillers(m.group("subj"))
    got = _items(subj, prev)
    return got or []


_WORDQ = r"(?:['\"‘“][^'\"’”]{2,40}['\"’”]|[A-Za-z][\w'-]*(?:\s+[A-Za-z][\w'-]*){0,4})"
_WORD3 = r"(?:['\"‘“][^'\"’”]{2,40}['\"’”]|[A-Za-z][\w'-]*(?:\s+[A-Za-z][\w'-]*){0,2}?)"
_TAIL_FILLER = r"(?:\s+(?:always|please|pls|plz|ok|okay|everywhere|every time|from now on|here|thanks|remember|though|too|ever|again))*"
_END = r"(?=\s*[,;.!]|\s*$|\s+(?:if|because|since|when|so|as|and|but)\b)"
_REPL_A = re.compile(
    rf"(?:don'?t|do not|dont|never|stop|avoid)\s+(?:ever\s+)?(?:using|use|say|saying|write|writing)\s+(?P<x>{_WORDQ})\s*[,;:]?\s*"
    rf"(?:and\s+|but\s+)?(?:instead\s+)?(?:use|say|write|go with)\s+(?P<y>{_WORDQ})(?:\s+instead)?\s*[.!]*$",
    re.I,
)
_REPL_B = re.compile(
    rf"^(?:use|say|write)\s+(?P<y>{_WORDQ})\s*,?\s+(?:instead of|rather than|not|and not|over)\s+(?P<x>{_WORDQ}){_TAIL_FILLER}\s*[.!]*$",
    re.I,
)
_REPL_C = re.compile(rf"^instead of\s+(?P<x>{_WORDQ})\s*,?\s*(?:use|say|write)\s+(?P<y>{_WORDQ})\s*[.!]*$", re.I)
# "call them backers not supporters", "it's hand-sewn not handmade", "say guides not instructors if it comes up"
_REPL_CUED = re.compile(
    rf"\b(?:call\s+(?:them|it|us|him|her|these|those)|(?:we|you|i)\s+(?:say|call\s+(?:them|it))|say|write|use|it'?s|it\s+is|its|they\s+are)\s+"
    rf"(?P<y>{_WORD3})\s*,?\s*(?:and\s+)?(?:not|rather than|instead of)\s+(?P<x>{_WORD3}){_END}",
    re.I,
)
# "employees -> teammates": an arrow says which word becomes which
_REPL_ARROW = re.compile(
    rf"^(?:replace\s+|swap\s+)?(?P<x>{_WORD3})\s*(?:->|=>|\u2192|\u21d2|-->)\s*(?P<y>{_WORD3}){_TAIL_FILLER}\s*[.!]*$",
    re.I,
)
_REPL_BARE = re.compile(rf"^(?P<y>{_WORD3})\s*,?\s+(?:and\s+)?not\s+(?P<x>{_WORD3}){_TAIL_FILLER}\s*[.!]*$", re.I)
_REPL_WRONG = re.compile(
    rf"^(?P<x>{_WORD3})\s+(?:is|are)\s+wrong\s*[,;:-]?\s*(?:it'?s|it\s+is|its|they\s+are|say|use|write|call\s+(?:them|it))\s+"
    rf"(?P<y>{_WORD3}){_TAIL_FILLER}\s*[.!]*$",
    re.I,
)
_NOT_WORD = re.compile(
    r"\d|\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|january|february|march|april|may|june|july|"
    r"august|september|october|november|december|today|tomorrow|yesterday)\b",
    re.I,
)


def _in_text(phrase: str, text: str) -> bool:
    """True if `phrase` occurs in `text` as whole words (case and hyphens ignored; a plural matches its singular)."""
    flat = lambda t: " " + " ".join(re.findall(r"[a-z0-9À-ɏ']+", re.sub(r"[-‐-―]", " ", t.lower()))) + " "  # noqa: E731
    words = flat(phrase).split()
    if not words:
        return False
    haystack = flat(text)
    last = words[-1]
    other = last[:-1] if last.endswith("s") and len(last) > 3 else last + "s"
    return any(" " + " ".join([*words[:-1], w]) + " " in haystack for w in (last, other))


_BRIT_TO_AM = [
    (re.compile(r"our(s|ed|ing|able|ite|ites)?$"), r"or\1"),
    (re.compile(r"isation(s)?$"), r"ization\1"),
    (re.compile(r"is(e|es|ed|ing)$"), r"iz\1"),
    (re.compile(r"(tre|tres)$"), lambda m: "ter" + ("s" if m.group(1).endswith("s") else "")),
    (re.compile(r"^grey"), "gray"),
    (re.compile(r"ogue(s)?$"), r"og\1"),
    (re.compile(r"^programme"), "program"),
    (re.compile(r"^cheque"), "check"),
    (re.compile(r"(cancel|travel|model|label|signal)l(ed|ing|er|ers)$"), r"\1\2"),
]


def _brit_to_american(w: str) -> str:
    w = w.lower()
    for pat, rep in _BRIT_TO_AM:
        n = pat.sub(rep, w)
        if n != w:
            return n
    return w


_AMERICAN_FORMS = re.compile(
    r"^(?:\w+iz(?:e|es|ed|ing|ation|ations)|colou?r\w*|favou?r\w*|honou?r\w*|humou?r\w*|flavou?r\w*|behaviou?r\w*|"
    r"neighbou?r\w*|labou?r\w*|cent(?:er|re)s?|theat(?:er|re)s?|catalog(?:ue)?s?|gr[ae]y)$",
    re.I,
)


def has_spelling_variant(text: str) -> bool:
    """True if the text contains a word spelled differently in British and American English ("colour", "organize"),
    so a rule or example built from it teaches one spelling."""
    return any(_brit_to_american(w) != w.lower() or _AMERICAN_FORMS.match(w) for w in re.findall(r"[A-Za-z]+", text))


def _spelling_variant(x: str, y: str) -> str | None:
    """ "colours not colors": the pair differs only as British and American spellings. Returns the one wanted."""
    if " " in x or " " in y or x.lower() == y.lower():
        return None
    if _brit_to_american(y) == x.lower():
        return "british"
    if _brit_to_american(x) == y.lower():
        return "american"
    return None


def _replace(s: str, prev: str = "") -> list[Structured]:
    """ "Don't write 'utilize', write 'use'" / "say 'tasty' instead of 'delectable'" / "backers not supporters":
    a preferred wording, not a ban. Without a verb ("guides not instructors") the replaced word must appear in
    the draft being corrected."""
    found: tuple[str, str] | None = None
    for pat in (_REPL_ARROW, _REPL_A, _REPL_B, _REPL_C, _REPL_WRONG, _REPL_CUED):
        m = pat.search(s)
        if m:
            found = (clean_phrase(m.group("x")), clean_phrase(m.group("y")))
            break
    if found is None and (m := _REPL_BARE.match(s)) is not None:
        x, y = clean_phrase(m.group("x")), clean_phrase(m.group("y"))
        if _in_text(x, prev):  # bare "X not Y": only a replacement if X was in the draft
            found = (x, y)
    if found is None:
        return []
    x, y = found
    if x[:1].isupper() and x[1:].islower() and y[:1].islower():
        x = x[0].lower() + x[1:]  # "Customers is wrong, it is clients"
    if (
        y[:1].isupper()
        and y[1:].islower()
        and " " not in y
        and s.lstrip().startswith(y)
        and not re.search(r"(?<=[a-z,] )" + re.escape(y) + r"\b", prev)
    ):
        y = y[0].lower() + y[1:]  # "Riders, not customers.": the capital only starts the sentence
    if not x or not y or x.lower() == y.lower() or _NOT_WORD.search(x + " " + y):
        return []
    if _STOP_FIRST.match(x) or _STOP_FIRST.match(y) or len(x.split()) > 4 or len(y.split()) > 4:
        return []
    if (v := _spelling_variant(x, y)) is not None:  # not a word choice: a spelling rule
        return [Structured("spelling", "spelling", f"Use {v.capitalize()} spelling.", v)]
    if _GREETING_WORD.match(x) and _GREETING_WORD.match(y):  # "Hi there, not Hey": a greeting rule, by its value
        y = y[:1].upper() + y[1:]
        return [Structured("greeting", "greeting", f"Open with '{y}', not '{x[:1].upper() + x[1:]}'.", y)]
    return [Structured("replace", "", f"Instead of '{x}', write '{y}'.", f"{x}>{y}")]


_BARE_NO = re.compile(
    r"^(?:and\s+|also\s+|plus\s+)?no\s+(?P<p>[A-Za-z][\w'-]*(?:\s+[A-Za-z][\w'-]*){0,5})"
    r"(?:,?\s+(?:either|please|ever|anymore|any more))?(?:,\s+(?:nobody|no one|everyone|i|we|it|that|they)\b.*)?[.!]*$",
    re.I,
)
_NOT_BANNABLE = re.compile(
    r"^(?:worr(?:y|ies)|problem|changes?|need|thanks|rush|hurry|idea|way|more|less|better|worse|good|bad|it|one|"
    r"changes needed|need to)$",
    re.I,
)
_AGAIN_Q = re.compile(
    r"^(?:and\s+|also\s+|plus\s+|ugh\s+|again\s+)*(?:the\s+)?(?:\"([^\"]{2,40})\"|“([^”]{2,40})”|‘([^’]{2,40})’|"
    r"(?<![\w'])'([^']{2,40})'(?!\w))\s+(?:thing|word|phrase)?\s*again\b|"
    r"^(?:and\s+|also\s+|plus\s+)*the\s+(?:\"([^\"]{2,40})\"|“([^”]{2,40})”|‘([^’]{2,40})’|(?<![\w'])'([^']{2,40})'(?!\w))\s+thing\b",
    re.I,
)


def bare_no(s: str, prev: str, context: bool = False) -> list[Structured]:
    """A bare "no X" is a ban when X is in the draft being corrected, or when the same turn already states rules.

    "no adventure of a lifetime" after a draft that says it, or "also no cosy vibes" next to a word limit.
    Never certain (the phrase boundary is a guess), so these are marked unsure: they are pre-ticked only
    once the same phrase has been seen in two chats."""
    m = _BARE_NO.match(s.strip())
    if m is None:
        return []
    p = re.sub(r"\s+(?:either|please|ever|anymore|any more)$", "", m.group("p").strip(), flags=re.I)
    p = _INTERJ.sub("", clean_phrase(p))
    more = re.match(r"^more\s+(?=\S)", p, re.I)
    if more:  # "no more unlock": a ban only when the word is in the draft, or the turn already states rules
        p = p[more.end() :]
        if not p or not (_in_text(p, prev) or context):
            return []
    if not p or _NOT_BANNABLE.match(p) or re.match(r"^(?:the|a|an|my|our|this|that|more|less|any)\b", p, re.I):
        return []
    n = len(p.split())
    known = _format("no " + p) or _style("no " + p)
    if known:
        return known  # "no emojis" is a formatting rule, not a banned word
    in_prev = _in_text(p, prev)
    if not in_prev and (not context or n > 5):
        return []
    if n == 1 and p.lower().endswith("ing") and not in_prev:
        return []  # "no blaming": an instruction about what to do, not a word to ban
    if in_prev and re.search(r"\bno\s+" + re.escape(p), re.sub(r"[-‐-―]", " ", prev), re.I):
        p = "no " + p  # "no pain no gain": the idiom starts with the word
    return [Structured("ban", "", ban_rule(p), p, False)]


def _trailing_items(s: str, start: int) -> list[Structured]:
    """What follows the last quoted phrase of a ban ("don't use 'X', and the dashes, and delve, and storytellers"):
    "the dashes" is a formatting rule and a bare word is another banned word. Stops at the first piece that is
    neither (so a trailing reason is never read as a rule)."""
    rest = s[start:].strip()
    if not re.match(r"^(?:,|and\b)", rest, re.I):
        return []
    out: list[Structured] = []
    for piece in re.split(r",\s*(?:and\s+)?|\s+and\s+", rest):
        p = re.sub(r"^(?:and|or|the|any|all)\s+", "", piece.strip(" ,.;!"), flags=re.I)
        p = _INTERJ.sub("", p).strip()
        if not p:
            continue
        if got := (_format("no " + p) or _style("no " + p)):
            out += got
        elif re.fullmatch(r"[A-Za-z][A-Za-z-]{3,}", p) and not _STOP_FIRST.match(p) and not _STOP_ITEM.match(p):
            out.append(Structured("ban", "", ban_rule(p), p, False))
        else:
            break
    return out


_BAD_WORD = re.compile(
    r"^(?:and\s+)?(?P<p>[A-Za-z][\w'-]*(?:\s+(?!is\b|are\b)[A-Za-z][\w'-]*)?)\s+(?:(?:is|are)\s+)?(?:not|no)\s+(?:a\s+)?(?:good|ok|okay)\s+"
    r"(?:words?|phrases?)\b",
    re.I,
)


def _draft_span(tail: str, draft: str) -> str:
    """The longest leading run of words of `tail` (3 or more words, up to 6) that the draft contains."""
    if not draft:
        return ""
    body = re.split(r"[.!?;,]|\s+[-–—]\s+", tail)[0]
    words = clean_phrase(body).split()
    for n in range(min(6, len(words)), 2, -1):
        cand = clean_phrase(" ".join(words[:n]))
        if re.fullmatch(r"[A-Za-z][A-Za-z' -]*", cand) and _in_text(cand, draft):
            return cand
    return ""


def _bans_raw(s: str, in_ban: bool, prev: str = "", context: bool = False) -> list[Structured]:
    got = _replace(s, prev)
    if got:
        return got
    if (bw := _BAD_WORD.match(s)) is not None:  # "artisanal is not good word"
        p = clean_phrase(bw.group("p"))
        if p:
            return [Structured("ban", "", ban_rule(p), p, False)]
    if (nb := _NOT_BARE.match(s)) is not None and prev:  # "Not gold standard." / "I said no serene"
        p = clean_phrase(nb.group("p"))
        if p and not _STOP_FIRST.match(p) and not _STOP_ITEM.match(p) and _in_text(p, prev):
            return [Structured("ban", "", ban_rule(p), p, False)]
    listed = _postfix_bans(s, prev) or _ban_list(s)
    if listed:
        return [Structured("ban", "", ban_rule(p), p) for p in dict.fromkeys(listed)]
    if _REPLACE.search(s):
        return []
    quoted = [clean_phrase(next(g for g in m.groups() if g)) for m in QUOTE_RE.finditer(s)]
    quoted = [q for q in quoted if q and len(q.split()) <= 10]
    first_q = QUOTE_RE.search(s)
    head_ok = bool(_BAN_HEAD.search(s[: first_q.start()])) if first_q else bool(_BAN_HEAD.search(s))
    if (
        first_q
        and first_q.start() <= 1
        and re.search(r"\b(?:hate|loathe|can'?t stand|sick of|tired of)\b", s[first_q.end() :], re.I)
    ):
        head_ok = True  # "'stunning' again, I hate it"
    elliptical = in_ban and re.match(r"^(?:or|and|nor|plus)\b", s, re.I) is not None
    if (qm := _QUOTED_NO.match(s)) is not None:  # "'game-changing', no."
        q = clean_phrase(next(g for g in qm.groups() if g))
        if q and len(q.split()) <= 4:
            return [Structured("ban", "", ban_rule(q), q)]
    if len(quoted) == 1 and first_q and _DISLIKE.search(s[first_q.end() :]) and len(s[: first_q.start()].split()) <= 4:
        return [Structured("ban", "", ban_rule(quoted[0]), quoted[0])]  # "the word 'hassle-free' I do not like it"
    if (am := _AGAIN_Q.match(s)) is not None:  # "the 'bespoke' thing again"
        q = clean_phrase(next(g for g in am.groups() if g))
        if q and len(q.split()) <= 4:
            return [Structured("ban", "", ban_rule(q), q, _in_text(q, prev))]
    phrases: list[str] = []
    om = re.search(r"\b(open|start|begin|lead|end|finish|close)\w*\s+(?:\w+\s+){0,2}with\b", s, re.I)
    opener = om is not None
    verb = "end with" if opener and om.group(1).lower() in ("end", "finish", "close") else "open with"
    sure = True
    extras: list[Structured] = []
    if quoted and (head_ok or elliptical):
        phrases = quoted
        extras = _trailing_items(s, [m.end() for m in QUOTE_RE.finditer(s)][-1])
    elif _BAN_HEAD.search(s):
        sure = False  # no quotes: the phrase boundaries are a guess
        if (m := _OPENER.search(s)) is not None:
            p = clean_phrase(m.group("p"))
            if not QUOTE_RE.search(m.group("p")):
                p = clean_phrase(re.split(r",|\s+(?:and|but|or)\s+", p)[0])
            if p and len(p.split()) <= 8 and (not _NOT_PHRASE_START.match(p) or _ALIAS_HINT.search(p)):
                phrases = [p]
                sure = len(p.split()) <= 2
        elif (m := _WORD_OF.search(s)) is not None:
            phrases = [clean_phrase(m.group("p"))]
        if not phrases and (m := _SAY_UNQUOTED.search(s)) is not None:
            tail = m.group("p")
            head, _, reason = tail.partition(",")
            if reason.strip() and len(reason.split()) >= 3 and len(head.split()) <= 3:
                full = _items(tail, prev)
                if (
                    full
                    and len(full) >= 2
                    and (
                        _LIST_END.search(tail)
                        or all(len(x.split()) == 1 for x in full)
                        or (len(full) >= 3 and all(len(x.split()) <= 3 for x in full))
                    )
                ):
                    pass  # "never use beautiful, curated or heritage": a list, every item is a phrase
                else:
                    tail = head  # "dont say magical, every photographer says magical": the reason is not the phrase
            phrases = _items(tail, prev) or []
            span = _draft_span(tail, prev)
            if span and (not phrases or len(span.split()) > len(" ".join(phrases).split())) and len(phrases) <= 1:
                phrases = [span]  # "dont say just checking in": the longest run of words that the draft contains
            sure = len(phrases) == 1 and re.fullmatch(r"[A-Za-z][A-Za-z-]{3,}", phrases[0]) is not None
        if not phrases:
            flat = re.sub(r"[-‐-―]", " ", s)
            for pat, _family, default in _ALIASES:
                if pat.search(flat) and not re.search(r"\b(?:every|each|all)\s+\w+\s+(?:email|message)\b", s, re.I):
                    phrases = [default]
                    sure = _family == "hope-well"  # a known cliche, said exactly: the phrase boundary is not a guess
                    break
    if not phrases and (am2 := _AVOID_LIST.match(s)) is not None:  # "Avoid unrivalled, first-rate and top-tier"
        items = _items(am2.group("p"), prev)
        if items and 2 <= len(items) <= 6:
            return [Structured("ban", "", ban_rule(p), p, False) for p in dict.fromkeys(items)]
    if not phrases and (dm := _DROP_UNQUOTED.match(s)) is not None:
        items = _items(dm.group("p"), prev)
        if items and len(items) <= 4:
            return [Structured("ban", "", ban_rule(p), p, False) for p in dict.fromkeys(items)]
    if not phrases:
        return bare_no(s, prev, context)
    out: list[Structured] = []
    seen: set[str] = set()
    for p in phrases:
        k = ban_key(p)
        if p and k not in seen:
            seen.add(k)
            if opener and len(p.split()) < 3 and not _REPLACE.search(s):  # 3 words or more is a phrase, not a greeting
                out.append(Structured("opener", "", f"Never {verb} '{p}'.", f"{verb}:{p}", sure))
            else:
                out.append(Structured("ban", "", ban_rule(p), p, sure))
    return out + [e for e in extras if e.text not in {o.text for o in out}]


# "ban both of those words", "never use those two words": the words were named earlier, and which ones is not
# in this clause. Resolved from the same turn when it names them, else not a rule at all (never a ban on "both
# of those words").
_BOTH_THOSE = re.compile(
    r"\b(?:both|all)\s+(?:of\s+)?(?:those|these)(?:\s+(?:two|three))?(?:\s+(?:words?|phrases?|terms?))?\b|"
    r"\b(?:those|these)\s+(?:two|three)\s+(?:words?|phrases?|terms?)\b|\bboth\s+(?:words|phrases|terms)\b|"
    r"\bboth\s+of\s+them\b|\b(?:those|these)\s+(?:words|phrases|terms)\b",
    re.I,
)
_NEVER_AGAIN = re.compile(r"^(?P<p>[^,.;!?]{2,40}?)[,\s]+never\s+again\s*[.!]*$", re.I)
_PLEASE_NOT_Q = re.compile(
    r"^(?:(?:and|also|ok|okay|ugh)\s+)*(?P<pl>please\s+)?not\s+(?:the\s+(?:word|phrase)\s+)?"
    r"(?:\"([^\"]{2,40})\"|\u201c([^\u201d]{2,40})\u201d|\u2018([^\u2019]{2,40})\u2019|(?<![\w'])'([^']{2,40})'(?!\w))(?P<rest>.*)$",
    re.I,
)
_DROP_THE = re.compile(
    r"^(?:(?:please|just|and|also|ok|okay)\s+)*(?:drop|ditch|scrap|lose|skip|cut|remove|delete|ban)\s+the\s+"
    r"(?P<p>[A-Za-z][\w'-]*(?:\s+[A-Za-z][\w'-]*)?)\s*[.!]*$",
    re.I,
)


def refers_to_earlier_words(s: str) -> bool:
    """True if the clause points at words named elsewhere ("ban both of those words")."""
    return _BOTH_THOSE.search(QUOTE_RE.sub(" ", s)) is not None


def _named_earlier(s: str, turn: str) -> list[str]:
    """The words a clause like "empower and supercharge, ban both of those words" means: quoted phrases or a bare
    list in the clause before the pointer, else in the sentence of the same turn before this one."""
    m = _BOTH_THOSE.search(s)
    heads = [s[: m.start()]] if m else []
    if turn.strip():
        heads.append(re.split(r"(?<=[.!?])\s+", turn.strip())[-1])
    for head in heads:
        head = re.sub(
            r"\b(?:please|ok|okay|and|also|so|ban|never use|never say|don'?t use|don'?t say|stop using|avoid|drop|lose|"
            r"no|those|these|the words?|the phrases?)\b",
            " ",
            head,
            flags=re.I,
        )
        got = _items(head.strip(" ,;:-.!?"))
        if got and len(got) >= 2:
            return got
    return []


_BARE_NOT_WORD = re.compile(
    r"^(?:(?:and|also|ok|okay)\s+)*(?:not|never)\s+(?P<w>[A-Za-z][A-Za-z'-]{3,24})\s*[.!]*$", re.I
)


def _bare_not_word(s: str, prev: str) -> list[Structured]:
    """ "Not rustic.": one word of the draft that the user rejects."""
    m = _BARE_NOT_WORD.match(_REASON_TAIL.sub("", s).strip())
    if m is None or m.group("w").lower() in _AGAIN_SKIP_WORDS or not _in_text(m.group("w"), prev):
        return []
    return [Structured("ban", "", ban_rule(m.group("w")), m.group("w"), False)]


_AGAIN_SKIP_WORDS = frozenset(["this", "that", "quite", "really", "sure", "yet", "now", "here", "much", "good", "bad"])


def _please_not(raw: str, prev: str) -> list[Structured]:
    """ "please not 'must-have', I not like this word": a quoted phrase after a bare "not" is a ban when the user
    asks nicely or says they dislike it."""
    m = _PLEASE_NOT_Q.match(raw)
    if m is None:
        return []
    q = clean_phrase(next(g for g in m.groups()[1:5] if g))
    if not q or len(q.split()) > 4:
        return []
    dislike = re.search(r"\bi\s+(?:not|don'?t|do not|no)\s+like\b|\bi\s+hate\b", m.group("rest"), re.I)
    if not (m.group("pl") or dislike):
        return []
    q = draft_spelling(q, prev)
    return [Structured("ban", "", ban_rule(q), q, False)]


def _bans(s: str, in_ban: bool, prev: str = "", context: bool = False, turn: str = "") -> list[Structured]:
    if _BOTH_THOSE.search(QUOTE_RE.sub(" ", s)) and _BAN_HEAD.search(s):
        words = _named_earlier(s, turn)
        return [Structured("ban", "", ban_rule(w), w, False) for w in dict.fromkeys(words)]
    if (m := _NEVER_AGAIN.match(s)) is not None:
        p = clean_phrase(m.group("p"))
        if (
            p
            and len(p.split()) <= 3
            and not _STOP_FIRST.match(p)
            and (_in_text(p, prev) or QUOTE_RE.search(m.group("p")))
        ):
            return [Structured("ban", "", ban_rule(p), p, False)]
    if (m := _DROP_THE.match(s)) is not None and _in_text(m.group("p"), prev):
        p = clean_phrase(m.group("p"))
        return [Structured("ban", "", ban_rule(p), p, False)]
    out = _bans_raw(s, in_ban, prev, context)
    fixed: list[Structured] = []
    for r in out:
        if r.kind == "ban" and prev and (v := draft_spelling(r.value, prev)) != r.value:
            r = Structured("ban", "", ban_rule(v), v, r.sure)
        fixed.append(r)
    return fixed


# ---------------------------------------------------------------- negation

_NEG = r"(?:never|don'?t|do not|dont|no|avoid|stop|not|shouldn'?t|mustn'?t|cannot|can'?t)"


def negated(s: str, verb: str) -> bool:
    """True if a negation comes before `verb` ("never begin with Hey", "don't write in the first person")."""
    return re.search(rf"\b{_NEG}\s+(?:ever\s+|to\s+|again\s+)?(?:\w+\s+){{0,2}}?(?:{verb})\b", s, re.I) is not None


# ---------------------------------------------------------------- sign-offs

_CLOSING = re.compile(
    r"^(?:thanks|thank you|many thanks|cheers|best|kind|warm|warmly|warmest|regards|yours|all the best|sincerely|"
    r"speak soon|talk soon|ta|take care|with thanks|respectfully|cordially|bye|love)\b",
    re.I,
)
_SIGNOFF_A = re.compile(
    r"\bsign(?:ing)?(?:[\s-]*(?:it\s+|them\s+)?off|\s+(?:it|them)(?=\s+(?:with|as)\b|\s+['\"‘“])|(?=\s+with\b))(?:\s+(?:(?-i:with)|as|using|is|(?:must|should|shoud|shld|shuld|has to|needs to|will)\s+be|to be)\b|\s*[:=-])?\s*(?P<v>.+)$",
    re.I,
)
_SIGNOFF_D = re.compile(
    r"^(?P<v>[A-Z][\w ]{2,30},\s*[A-Z]\w+(?:\s+[A-Z]\w+)?)\s+(?:not|rather than|instead of)\s+\w", re.I
)
_QUOTED_TAIL = re.compile(r"\s+(?:like always|as always|as usual|like usual|every time|each time)$", re.I)
_VALUE_CUT = re.compile(
    r"\s+[—–-]\s+.*$|\s+and\s+(?:no|don'?t|dont|never|also|keep|use|sign|write|make)\b.*$|\.\s+[A-Z].*$|"
    r"\s+(?:please|pls|plz|every time|each time|like always|as always|as usual|like usual|again|remember|"
    r"not\s+\w+(?:\s+\w+)?)\s*[.!]*$",
    re.I,
)
_SIGNOFF_B = re.compile(
    r"^(?P<v>.+?)\s+as\s+(?:the\s+|my\s+|your\s+)?sign[\s-]*off(?:\s+(?:please|pls|thanks))?\s*[.!]*$", re.I
)
_SIGNOFF_C = re.compile(r"\b(?:end|close|finish)(?:ing)?\s+(?:\w+\s+){0,2}?with\s+(?P<v>.+)$", re.I)


def signoff_rule(value: str) -> str:
    return f"Sign off with '{value}'."


def _signoff(s: str) -> list[Structured]:
    s = undictate(s)
    if (m := _SIGNOFF_D.match(s)) is not None and _CLOSING.match(m.group("v")):
        return [Structured("signoff", "signoff", signoff_rule(m.group("v")), m.group("v"))]
    for pat in (_SIGNOFF_B, _SIGNOFF_A, _SIGNOFF_C):
        m = pat.search(s)
        if not m:
            continue
        is_neg = negated(s[: m.start("v")], r"sign(?:ing)?(?:[\s-]*(?:it\s+|them\s+)?off)?|end|close|finish")
        raw = undictate(re.sub(r"^[-:=\u2013\u2014]+\s*", "", m.group("v").strip()))
        q = QUOTE_RE.search(raw)
        if q is not None and q.start() <= 12:
            v = clean_phrase(_QUOTED_TAIL.sub("", next(g for g in q.groups() if g)))
        else:
            v = clean_phrase(_VALUE_CUT.sub("", raw))
            v = clean_phrase(re.sub(r"\s+(?:not|rather than|instead of)\s+.*$", "", v, flags=re.I))
        v = re.sub(r"^(?:a\s+)?(?:simple\s+|plain\s+)?['\"‘“]|['\"’”]$", "", v).strip()
        v = re.sub(r"^(?:always|just|normally|usually|still)\s+(?=[A-Z])", "", v)
        if q is None or q.start() > 12:
            v = strip_filler_tail(v, thanks=False)  # "Cheers, Sam always": only a quoted value is kept as typed
        if _CLOSING.match(v) and v[:1].islower():
            v = v[0].upper() + v[1:]  # dictation: "regards, Acme Freight Operations"
        if is_neg:  # "never sign off with 'Best'" is not "sign off with 'Best'": it is a ban on that closing
            v = re.sub(r"\s+(?:anymore|any more|again|ever|please|at all)$", "", v, flags=re.I)
            if v and len(v.split()) <= 3 and not re.match(r"^(?:a|an|the|your|any)\b", v, re.I):
                return [Structured("opener", "", f"Never end with '{v}'.", f"end with:{v}", q is not None)]
            return []
        explicit = (
            pat is not _SIGNOFF_C
        )  # "sign off with X": X can be any closing line; "end with X" must look like one
        if (
            v
            and len(v.split()) <= 8
            and (explicit or _CLOSING.match(v))
            and not re.match(r"^(?:a|an|the|your)\b", v, re.I)
        ):
            return [Structured("signoff", "signoff", signoff_rule(v), v)]
    return []


_GREETING = re.compile(r"\b(?:open|start|begin|greet)(?:ing)?\s+(?:\w+\s+){0,3}?(?:with|using)\s+(?P<v>.+)$", re.I)
_GREETING_WORD = re.compile(
    r"^(?:hi|hello|hey|hiya|heya|howdy|ahoy|yo|dear|good (?:morning|afternoon|evening)|morning|evening|greetings)\b",
    re.I,
)


_GREETING_NOT = re.compile(
    r"^(?:use\s+|say\s+|start with\s+|open with\s+)?'?(?P<v>hi|hello|hey|hiya|good morning|morning)\b'?,?\s+"
    r"(?:and\s+)?not\s+'?(?P<n>dear|hello|hi|hey|hiya|to whom it may concern)\b'?\s*[.!]*$",
    re.I,
)


_GREETING_TOP = re.compile(
    r"^(?:(?:and|also|oh and|ok|okay)\s+)*(?:(?:we|you)\s+(?:always\s+)?(?:say|use)\s+|(?:use|say|put|have)\s+)?"
    r"(?P<v>(?:hi|hello|hey|hiya|dear|good\s+(?:morning|afternoon)|morning|greetings)(?:\s+[A-Za-z']+){0,2}?)\s+"
    r"(?:at|on)\s+the\s+(?:top|start|beginning)\b(?P<rest>.*)$",
    re.I,
)


def _greeting_at_the_top(s: str) -> list[Structured]:
    """ "Hiya at the top, not Dear", "Dear at the top": the greeting to open with."""
    m = _GREETING_TOP.match(s)
    if m is None or re.search(r"\b(?:never|don'?t|do not|no|not)\s+$", s[: m.start("v")], re.I):
        return []
    v = clean_phrase(m.group("v"))
    v = v[:1].upper() + v[1:]
    neg = re.match(r"^[,\s]*(?:and\s+)?not\s+'?(?P<n>\w+(?:\s+\w+)?)'?\s*[.!]*", m.group("rest"), re.I)
    if neg and _GREETING_WORD.match(neg.group("n")) and neg.group("n").lower() != v.lower():
        n = clean_phrase(neg.group("n"))
        return [Structured("greeting", "greeting", f"Open with '{v}', not '{n[:1].upper() + n[1:]}'.", v)]
    return [Structured("greeting", "greeting", f"Open with '{v}'.", v)]


_GREETING_AS = re.compile(
    r"^(?:(?:and|also|oh and|ok|okay)\s+)*(?:use\s+|say\s+)?(?P<v>(?:hi|hello|hey|hiya|dear|good\s+(?:morning|afternoon|evening)|"
    r"morning|evening|greetings)(?:\s+[A-Za-z']+){0,3}?)\s+as\s+(?:the\s+|my\s+|your\s+)?(?:greeting|opener|opening|salutation)\b",
    re.I,
)


def _greeting(s: str) -> list[Structured]:
    if got := _greeting_at_the_top(s):
        return got
    if (ga := _GREETING_AS.match(s)) is not None:  # "good morning as the greeting please"
        v = clean_phrase(ga.group("v"))
        return [Structured("greeting", "greeting", f"Open with '{v[:1].upper() + v[1:]}'.", v[:1].upper() + v[1:])]
    if negated(s, r"open(?:ing)?|start(?:ing)?|begin(?:ning)?|greet(?:ing)?"):
        return []  # "never begin with Hey": handled as a ban, not as "Open with 'Hey'"
    m = _GREETING_NOT.match(s)
    if m:
        v, n = m.group("v").capitalize(), m.group("n").capitalize()
        return [Structured("greeting", "greeting", f"Open with '{v}', not '{n}'.", v)]
    m = _GREETING.search(s)
    if not m:
        return []
    q = QUOTE_RE.search(m.group("v"))
    raw = m.group("v")
    neg = re.search(r",?\s+(?:and\s+)?not\s+'?(?P<n>\w+(?:\s+\w+)?)'?\s*[.!]*$", raw, re.I)
    v = (
        clean_phrase(next(g for g in q.groups() if g))
        if q
        else strip_filler_tail(clean_phrase(raw[: neg.start()] if neg else raw))
    )
    if _GREETING_WORD.match(v) and len(v.split()) <= 6:
        never = re.search(
            r"(?:never|not|instead of|rather than)\s+(?:say\s+|use\s+)?(?:['\"‘“]([^'\"’”]{2,40})['\"’”]|(\w+(?:\s+\w+)?)\s*[.!]*$)",
            raw,
            re.I,
        )
        if never and (q or never.group(2)):
            bad = clean_phrase(never.group(1) or never.group(2))
            if bad and bad.lower() != v.lower() and len(bad.split()) <= 3:
                return [
                    Structured("greeting", "greeting", f"Open with '{v}'.", v),
                    Structured("opener", "", f"Never open with '{bad}'.", f"open with:{bad}"),
                ]
        if neg and not q:
            return [Structured("greeting", "greeting", f"Open with '{v}', not '{clean_phrase(neg.group('n'))}'.", v)]
        return [Structured("greeting", "greeting", f"Open with '{v}'.", v)]
    return []


# ---------------------------------------------------------------- limits, spelling, person, formatting

_UNIT = (
    r"(?P<u>words?|sentences?|lines?|paragraphs?|characters?|chars|bullets?|bullet\s+points?|hashtags?|emojis?|"
    r"exclamation\s+(?:marks?|points?)|exclamations|questions?|links?|headings?|adjectives?|adverbs?|ellipses|dashes)"
)
# a countable thing named only by "N <thing> max": any noun except those that count time, money or people
_ANY_UNIT = r"(?P<u>(?!(?:minutes?|hours?|days?|weeks?|months?|years?|times?|pounds?|dollars?|euros?|people|guests?|items?|more|less|please|pls|plz|thanks|tops|only|max|maximum|ok|okay|each|ever|always|everywhere)\b)[a-z]+(?:\s+(?:marks?|points?))?)"
_MAXWORD = r"(?:max(?:imum)?|at most|or (?:fewer|less)|tops|limit)"
_LIMIT_PRE = re.compile(
    r"(?:\b(?:keep|hold|stick|limit|cap)\s+(?:it|this|them|each\s+\w+|posts?|captions?|emails?|replies|messages?)"
    r"\s+(?:to|at|under|below|within)|\bcap(?:ped)?\s+(?:it\s+|them\s+)?(?:at|to)|\b(?:under|below|max(?:imum)?(?:\s+of)?|at most|no more than|within|"
    r"less than|fewer than|up to|limit(?:ed)?\s+to|capped\s+at|only|not\s+more\s+than))\s+(?P<n>"
    + _NUM
    + r")\s+"
    + _UNIT
    + r"\b",
    re.I,
)
_LIMIT_NOUN_NUM_MAX = re.compile(  # "hashtags two max"
    r"\b" + _UNIT + r"s?\s+(?P<n>" + _NUM + r")\s+" + _MAXWORD + r"\b", re.I
)
_LIMIT_POST = re.compile(r"\b(?P<n>" + _NUM + r")\s+" + _UNIT + r"\s+" + _MAXWORD + r"\b", re.I)
_LIMIT_POST_ANY = re.compile(r"\b(?P<n>" + _NUM + r")\s+" + _ANY_UNIT + r"\s+" + _MAXWORD + r"\b", re.I)
_LIMIT_MAX_PRE_ANY = re.compile(
    r"\b(?:max(?:imum)?(?:\s+of)?|at most|no(?:t)? more than)\s+(?P<n>"
    + _NUM
    + r")\s+"
    + _ANY_UNIT
    + r"(?=\s*[.,;!]|\s*$)",
    re.I,
)
_LIMIT_TAIL = re.compile(
    r"\b(?P<u>hashtags?|emojis?)\b[^.!?]{0,20}?,\s*(?P<n>" + _NUM + r")\s+(?:max(?:imum)?|tops|or (?:fewer|less))\b",
    re.I,
)
_LIMIT_BUT = re.compile(  # "you can use emojis but three at most"
    r"\b(?P<u>hashtags?|emojis?)\s+but\s+(?:only\s+)?(?P<n>" + _NUM + r")\s+" + _MAXWORD + r"\b", re.I
)
_LIMIT_COLON = re.compile(
    r"\b(?P<u>hashtags?|emojis?)\s*[:=]\s*(?:max(?:imum)?\s*|at most\s*|up to\s*)?(?P<n>\d{1,2})\b", re.I
)
_LIMIT_BARE = re.compile(
    r"^(?P<n>" + _NUM + r")\s+(?P<u>hashtags?|emojis?)\s*(?:please|pls|plz|tops|only|max|,?\s*not\s+\w+)?\s*[.!]*$",
    re.I,
)


def canon_unit(u: str) -> str:
    """Plural, canonical name of a counted thing: "exclamation mark" -> "exclamation marks", "bullet point" -> "bullets"."""
    u = " ".join(u.lower().split())
    if u.startswith("exclamation"):
        return "exclamation marks"
    if u.startswith("bullet"):
        return "bullets"
    if u in ("char", "chars", "character", "characters"):
        return "characters"
    if u == "ellipses":
        return u
    if u.endswith("ies"):
        return u
    return u if u.endswith("s") and not u.endswith("ss") else u + "s"


def limit_rule(n: int, unit: str) -> str:
    u = canon_unit(unit)
    word = u if n != 1 else (u[:-1] if u != "ellipses" else "ellipsis")
    if u == "sentences":
        return f"Keep it to {n} {word}."
    if u in ("words", "characters", "lines", "paragraphs"):
        return f"Keep it under {n} {word}."
    return f"Use at most {n} {word}."


_SENT_LEN = re.compile(
    r"\bsentences?\b[^.!?]{0,30}?\b(?:under|below|less than|fewer than|max(?:imum)?(?: of)?|at most|no more than|"
    r"no longer than|up to|of)\s+(?P<n>" + _NUM + r")\s+words?\b|"
    r"\b(?P<m>" + _NUM + r")\s+words?\s+(?:per|a|each|to a)\s+sentence\b",
    re.I,
)


_SUBJ_LIMIT = re.compile(
    r"\bsubject(?:\s+lines?)?\b[^.!?]{0,40}?\b(?:under|below|max(?:imum)?(?:\s+of)?|at most|no more than|less than|within|up to|"
    r"shorter than)\s+(?P<n>" + _NUM + r")\s+(?P<u>chars?|characters|words?)\b|"
    r"\b(?P<m>"
    + _NUM
    + r")\s+(?P<v>chars?|characters|words?)\s+(?:max(?:imum)?\s+)?(?:for|on|in)\s+(?:the\s+)?subject",
    re.I,
)


_LIMIT_NOUN_MAX = re.compile(
    r"\b"
    + _UNIT
    + r"s?\s*[:,-]?\s*(?:max(?:imum)?|tops|limit(?:\s+of)?|up\s+to|at\s+most)\s*[:=]?\s*(?P<n>"
    + _NUM
    + r")\b",
    re.I,
)
# "maximum 2 please", "max two": the thing counted is named earlier in the clause or in the turn
_LIMIT_BARE_MAX = re.compile(
    r"\b(?:max(?:imum)?(?:\s+of)?|at\s+most|no\s+more\s+than|tops|up\s+to)\s+(?P<n>" + _NUM + r")\b"
    r"(?:\s*(?:please|pls|plz|only|tops|thanks|ok|okay|each|everywhere))*\s*[.!]*$",
    re.I,
)
_LIMIT_BARE_POST = re.compile(
    r"^(?P<n>" + _NUM + r")\s+(?:max(?:imum)?|tops|at\s+most)(?:\s*(?:please|pls|plz|thanks))*\s*[.!]*$", re.I
)


def _limit(s: str, turn: str = "") -> list[Structured]:
    sj = _SUBJ_LIMIT.search(s)
    if sj:
        n = _num(sj.group("n") or sj.group("m"))
        unit = (sj.group("u") or sj.group("v")).lower()
        unit = "words" if unit.startswith("word") else "characters"
        return [Structured("limit", "limit:subject", f"Keep the subject line under {n} {unit}.", str(n))]
    sl = _SENT_LEN.search(s)
    if sl:
        n = _num(sl.group("n") or sl.group("m"))
        return [Structured("limit", "limit:sentence-words", f"Keep each sentence under {n} words.", str(n))]
    m = (
        _LIMIT_PRE.search(s)
        or _LIMIT_POST.search(s)
        or _LIMIT_COLON.search(s)
        or _LIMIT_BUT.search(s)
        or _LIMIT_TAIL.search(s)
        or _LIMIT_BARE.search(s)
        or _LIMIT_NOUN_MAX.search(s)
        or _LIMIT_NOUN_NUM_MAX.search(s)
        or _LIMIT_POST_ANY.search(s)
        or _LIMIT_MAX_PRE_ANY.search(s)
    )
    if not m and (bm := _LIMIT_BARE_MAX.search(s) or _LIMIT_BARE_POST.search(s)) is not None:
        noun = countable_in(s[: bm.start()]) or countable_in(turn)
        if noun:
            n = _num(bm.group("n"))
            u = canon_unit(noun)
            return [Structured("limit", f"limit:{u}", limit_rule(n, u), str(n))]
    if not m:
        return []
    n = _num(m.group("n"))
    u = canon_unit(m.group("u"))
    return [Structured("limit", f"limit:{u}", limit_rule(n, u), str(n))]


_SPELL = re.compile(
    r"\b(?P<v>brit+(?:i?sh)?|uk|american|amer[ie]can|(?-i:US))\b(?:\s+english)?\s+spel{1,2}(?:ing|ings|ng|ign)?\b|"
    r"\bspell(?:ing)?\s+(?:it\s+|things\s+)?(?:in\s+|the\s+)?(?P<w>british|american|uk)\b|"
    r"\b(?P<x>british|american|uk|(?-i:US))\s+english\b|"
    r"\benglish\s+spell(?:ing)?\b[^.]{0,30}?\bnot\s+(?P<y>american|british|uk|(?-i:US))\b|"
    r"^(?P<q>british|american)\s*,?\s*(?:not|never|instead of|rather than)\s+(?:american|british)\b|"
    r"\b(?:we'?re|we\s+are|i'?m|i\s+am)\s+(?:a\s+|an\s+)?(?P<z>american|british|uk|(?-i:US))\s+(?:company|business|firm|brand|studio|shop)\b[^.]{0,6}\bso\b",
    re.I,
)


_COMPANY_SPELLING = re.compile(
    r"\b(?:we'?re|we\s+are|i'?m|i\s+am)\s+(?:a\s+|an\s+)?(?:american|british|uk|(?-i:US))\s+\w+", re.I
)


def _spelling(s: str) -> list[Structured]:
    m = _SPELL.search(s)
    if not m:
        return []
    v = (m.group("v") or m.group("w") or m.group("x") or m.group("y") or m.group("z") or m.group("q")).lower()
    v = "british" if v in ("uk",) or v.startswith("brit") else "american"
    if m.group("y"):  # "english spelling please, not american"
        v = "american" if v == "british" else "british"
        return [Structured("spelling", "spelling", f"Use {v.capitalize()} spelling.", v)]
    if negated(s[: m.start()], r"use|using|write|writing|spell|spelling|go|with"):
        v = "american" if v == "british" else "british"  # "don't use American spelling" means the other one
        return [Structured("spelling", "spelling", f"Use {v.capitalize()} spelling.", v, sure=False)]
    return [Structured("spelling", "spelling", f"Use {v.capitalize()} spelling.", v)]


_PERSON = re.compile(r"\b(first|second|third)[\s-]person(?:\s+(plural|singular))?\b", re.I)
_WE_NOT_I = re.compile(
    r"(?:\bwrite\s+(?:it\s+)?as\s+(?:we|us)\b|(?<![\w'])'?we'?\s*,?\s*(?:and\s+)?(?:not|never|instead of|rather than)\s*,?\s*'?I'?(?![\w'])"
    r"|\bsay\s+'?we'?\b|(?<![\w'])'?I'?\s*(?:->|\u2192|=>)\s*'?we'?(?![\w'])"
    r"|(?:^|\bits\s+|\bit's\s+|\bit is\s+)'?(?:we|us)'?(?:\s+now)?\s*,?\s*(?:not|never|instead of|rather than)\s*,?\s*'?(?:i|me)'?(?![\w'])"
    r"|\b(?:use|switch(?:ed|ing)?\s+to|go(?:ing)?\s+with|write\s+with)\s+'?we'?(?![\w'])(?!\s*(?:and|or)\s+'?I\b)"
    r"|(?<![\w'])so\s+(?:it'?s\s+)?'?we'?\s*(?:now)?\s*[.!]*$)",
    re.I,
)
_I_NOT_WE = re.compile(
    r"(?:\b(?i:write)\s+(?:it\s+)?(?i:as)\s+(?:me|I)\b|(?<![\w'])'?I'?\s*,?\s*(?:and\s+)?(?:not|never|instead of|rather than)\s*,?\s*'?we'?(?![\w'])"
    r"|\b(?i:say)\s+'?I'?\s+not\b|(?<![\w'])'?(?i:we)'?\s*(?:->|\u2192|=>)\s*'?I'?(?![\w'])"
    r"|(?i:(?:^|\bits\s+|\bit's\s+|\bit is\s+))'?(?i:i|me)'?(?i:\s+now)?\s*,?\s*(?i:not|never|instead of|rather than)\s*,?\s*'?(?i:we|us)'?(?![\w'])"
    r"|\b(?i:use|switch(?:ed|ing)?\s+to|go(?:ing)?\s+with)\s+'?I'?(?![\w'])(?!\s*(?i:and|or)\s+'?we\b))",
)


def _person(s: str) -> list[Structured]:
    if negated(s, r"write|writing|speak|use|using|keep|be|talk|sound") and not re.search(r"\bnot\s+'?I'?\b", s):
        return []  # "don't write in the first person" stays as written
    m = _PERSON.search(s)
    if m and re.search(r"\b(?:write|writing|speak|use|keep|in|from|as)\b", s, re.I):
        v = m.group(1).lower()
        if m.group(2):
            v += " " + m.group(2).lower()
            mark = "'we', not 'I'" if m.group(2).lower() == "plural" else "'I', not 'we'"
            text = f"Write in the {m.group(1).lower()} person {m.group(2).lower()} ({mark})."
            return [Structured("person", "person", text, v)]
        return [Structured("person", "person", f"Write in the {v} person.", v)]
    if _WE_NOT_I.search(s):
        return [Structured("person", "person", "Write in the first person plural ('we', not 'I').", "first plural")]
    if _I_NOT_WE.search(s) and not re.search(r"\bnot\s+'?I'?\b", s):
        return [Structured("person", "person", "Write in the first person singular ('I', not 'we').", "first singular")]
    return []


NOX_NOUN = (
    r"(?:emojis?|emoticons?|exclamation(?:\s+marks?|\s+points?)?|exclamations|em[\s-]?dash(?:es)?|long\s+dash(?:es)?|"
    r"dashes|jargon|buzzwords?|hashtags?|bullet(?:\s+points?|s)?|headings?|headers?|bold|italics|"
    r"caps|all caps|ellipsis|ellipses|filler|fluff|preamble|intro(?:duction)?|apolog(?:y|ies)|"
    r"pleasantries|small talk|sign-?off|greeting|salutation|disclaimers?|caveats?|hedging|adverbs|"
    r"clich[eé]s?|idioms?|puns?|slang|contractions|abbreviations|acronyms|semicolons|colons|"
    r"parentheses|brackets|quotes|quotation marks)"
)
_FORMAT = re.compile(
    r"^(?:(?:no(?:\s+more(?!\s+than))?|without|skip|lose|cut|ditch|drop|remove|delete)|(?:do not|don'?t|never|avoid|stop)"
    r"(?:\s+(?:using|use|including|include|adding|add|putting|put|writing|write|with))?|"
    r"(?:i'?m\s+)?not\s+(?:keen\s+on|a\s+fan\s+of|into)|i\s+(?:dislike|hate)|can'?t\s+stand)"
    r"\s+(?:the\s+|any\s+|all\s+|those\s+|these\s+)?(?P<n>" + NOX_NOUN + r")\b(?P<rest>.*)$",
    re.I,
)
_NOUN_CANON = [
    (re.compile(r"emoji|emoticon", re.I), "emojis"),
    (re.compile(r"exclamation", re.I), "exclamation marks"),
    (re.compile(r"hashtag", re.I), "hashtags"),
    (re.compile(r"dash", re.I), "em dashes"),
    (re.compile(r"bullet", re.I), "bullet points"),
    (re.compile(r"^(?:all )?caps$", re.I), "all caps"),
    (re.compile(r"ellips", re.I), "ellipses"),
    (re.compile(r"^buzzword", re.I), "buzzwords"),
    (re.compile(r"^sign-?off$", re.I), "sign-off"),
]


_REPL_TAIL = re.compile(r"^\s*[,;]?\s*(?:and\s+)?(?:instead\s+)?(?:use|write|try|go with|say)\b.*$", re.I)


def _format(s: str) -> list[Structured]:
    m = _FORMAT.match(s)
    if not m:
        return []
    rest = re.sub(
        r"^\s*[—–-]+\s*(?:i\s+mean\s+)?(?:the\s+)?(?:em|en|long)[\s-]?dash(?:es)?\b", "", m.group("rest"), flags=re.I
    )
    where = ""
    if not (_TAIL_OK.match(rest) or _REPL_TAIL.match(rest)):
        w = _WHERE.match(rest)
        if w is None or _REASON_TAIL.search(rest):
            return []
        q = " ".join(w.group("q").split())
        if not _WHERE_GENERIC.match(q) and not _REPL_TAIL.match(w.group("t")):
            where = " " + q
    noun = " ".join(m.group("n").lower().split())
    for pat, canon in _NOUN_CANON:
        if pat.search(noun):
            noun = canon
            break
    return [Structured("format", "", f"No {noun}{where}.", noun + where)]


_STYLE: list[tuple[re.Pattern[str], str, str]] = [
    (
        re.compile(
            r"^(?:(?:please|and|also)\s+)*(?:use|keep|add)\s+(?:the\s+)?(?:serial|oxford)\s+comma\s*[.!]*$", re.I
        ),
        "Use the serial comma.",
        "serial comma",
    ),
    (
        re.compile(
            r"^(?:(?:use\s+)?(?:the\s+)?|in\s+(?:the\s+)?)imperative(?:\s+(?:mood|form|voice))?(?:\s+(?:in|for)\s+[\w ]{3,30})?\s*[.!]*$",
            re.I,
        ),
        "Use the imperative mood in commit subjects.",
        "imperative",
    ),
    (
        re.compile(
            r"\b(?:active voice|(?:avoid|no|stop using|don'?t use|drop)\s+(?:the\s+)?passive(?:\s+voice)?)\b", re.I
        ),
        "Use the active voice.",
        "active voice",
    ),
    (re.compile(r"\bplain[\s-]english\b", re.I), "Use plain English.", "plain english"),
    (
        re.compile(
            r"\bsentence[\s-]case\b(?:\s+(?:for|in|on)\s+(?:all\s+|the\s+|my\s+|our\s+)?headings?|\s+headings?)?", re.I
        ),
        "Use sentence case for headings.",
        "sentence case",
    ),
    (
        re.compile(r"\bconventional[\s-]commits?\b", re.I),
        "Use conventional commit prefixes (fix:, feat:).",
        "conventional commits",
    ),
    (
        re.compile(
            r"\b(?:no|avoid|stop|never(?:\s+use|\s+ask)?|(?:don'?t|do\s+not)\s+(?:use|ask)|drop)\s+(?:any\s+)?rhetorical\s+questions?\b",
            re.I,
        ),
        "Do not use rhetorical questions.",
        "rhetorical questions",
    ),
    (
        re.compile(
            r"\b(?:use|put|write)\s+(?:it\s+)?(?:in\s+)?bullet(?:ed)?(?:\s+points?)?\s+for\s+(?:lists?|checklists?|steps)\b",
            re.I,
        ),
        "Use bullet points for lists.",
        "bullets for lists",
    ),
]


_USE_QUOTED = re.compile(
    r"^(?:(?:always|please|just|and|also)\s+)*(?:use|say|write)\s+(?:the\s+)?(?:(?:word|term|phrase)\s+)?"
    r"(?:\"(?P<a>[^\"]{2,40})\"|\u201c(?P<b>[^\u201d]{2,40})\u201d|\u2018(?P<c>[^\u2019]{2,40})\u2019|(?<![\w'])'(?P<d>[^']{2,40})'(?!\w))"
    r"(?P<rest>[^,;.!?]*)[.!]*$",
    re.I,
)
_USE_BARE = re.compile(
    r"^(?:(?:please|just|and|also)\s+)*always\s+(?:use|say|write)\s+(?:the\s+)?(?:(?:word|term|phrase)\s+)?"
    r"(?P<w>[A-Za-z][\w-]{2,24})(?P<rest>(?:\s+(?:for|when|in|on)\s+[\w' -]{3,40})?)\s*[.!]*$",
    re.I,
)
_USE_REST_STOP = re.compile(r"\b(?:not|instead|rather|never|than)\b|\s->\s", re.I)
_USE_CONTEXT = re.compile(
    r"^\s+(?:for|when|in|on)\s+(?P<c>[\w' -]{3,40}?)(?:\s+(?:like|as)\s+(?:i|we)\s+\w+)?\s*$", re.I
)
_SENTENCE_START_BAN = re.compile(
    r"^(?:(?:please|and|also)\s+)*(?:don'?t|do not|never|avoid|stop)\s+(?:ever\s+)?(?:start|begin|open)\w*\s+"
    r"(?:a\s+|any\s+|your\s+|the\s+|every\s+|each\s+)?(?:sentences?|lines?|paragraphs?)\s+with\s+"
    r"['\"\u201c\u2018]?(?P<w>[A-Za-z][\w' -]{0,28}?)['\"\u201d\u2019]?\s*(?:again|please|ok)?\s*[.!]*$",
    re.I,
)


def _use_word(s: str) -> list[Structured]:
    """ "Use 'journey' for onboarding topics": a word the user asks for. Said in different words in two chats it is
    still one rule, so it has a fixed shape."""
    if (m := _SENTENCE_START_BAN.match(s)) is not None:
        w = clean_phrase(m.group("w"))
        if w and len(w.split()) <= 2:
            w = w[:1].upper() + w[1:]
            return [Structured("opener", "", f"Never start a sentence with '{w}'.", f"sentence start:{w}")]
    m = _USE_QUOTED.match(s)
    if m is None and (bm := _USE_BARE.match(s)) is not None:  # "Always say artisan when you describe the bread"
        w = bm.group("w")
        if not _STOP_FIRST.match(w) and w.lower() not in ("it", "this", "that", "them", "bullets", "plain", "simple"):
            tail = bm.group("rest").strip()
            return [Structured("use", "", f"Use '{w}'{(' ' + tail) if tail else ''}.", w)]
        return []
    if m is None or _USE_REST_STOP.search(m.group("rest")):
        return []
    x = clean_phrase(next(g for g in m.group("a", "b", "c", "d") if g))
    if not x or len(x.split()) > 4:
        return []
    ctx = _USE_CONTEXT.match(m.group("rest"))
    if ctx is not None:
        return [
            Structured(
                "use", "", f"Use '{x}' {m.group('rest').strip().split()[0].lower()} {ctx.group('c').strip()}.", x
            )
        ]
    if m.group("rest").strip() and not re.fullmatch(
        r"\s*(?:like\s+(?:i|we)\s+\w+|please|always|every time)?\s*", m.group("rest"), re.I
    ):
        return []
    return [Structured("use", "", f"Use '{x}'.", x)]


def _style(s: str) -> list[Structured]:
    for pat, text, value in _STYLE:
        if pat.search(s):
            return [Structured("format", f"style:{value}", text, value)]
    return _use_word(s)


# ---------------------------------------------------------------- public API


_POLITE_START = re.compile(r"^(?:(?:can|could|would|will)\s+you\s+)(?:please\s+)?", re.I)


_JUSTIFY = re.compile(
    r"[,;]?\s+(?:same\s+as\s+(?:always|usual|before|last\s+time|the\s+\w+(?:\s+\w+)?)|like\s+(?:always|usual|before)|"
    r"like\s+(?:i|we|you)\s+(?:always|usually|normally|did|do)\b(?:\s+\w+){0,2}|like\s+(?:in\s+)?(?:the|my|our|last)\s+\w+(?:\s+\w+)?|"
    r"like\s+(?:on|in|for|with)\s+(?:all|every|each)\s+(?:(?:of\s+)?(?:our|my|the)\s+)?\w+|"
    r"as\s+(?:always|usual|before|per\s+usual))(?:\s+(?:please|pls|thanks))?\s*[.!]*$",
    re.I,
)  # "open with Hi Sam, same as always": the value stops before the justification
_JUSTIFY_HEAD = re.compile(r"\b(?:open|start|begin|sign|end|close|finish|greet|keep|use|say|put|under|max)\w*\b", re.I)
_REASON_FIRST = re.compile(
    r"^(?:it'?s|its|it is|this is|that'?s|that is|we are|we'?re|i am|i'?m|i'?ve|i have|i had|i got|we'?ve|we have|he'?s|she'?s)\b[^,;]{0,40},?\s+so\s+(?P<r>\S.*)$",
    re.I,
)  # "It's just me, so use I not we": the rule follows the reason
_SHORTHAND_WITH = re.compile(r"\bw/\s*", re.I)  # "open w/ Hey there"
_START_ALWAYS = re.compile(r"\b((?:start|begin|open)\w*)\s+always\b(?!\s+with\b)", re.I)  # "start always Dear friends"
_BARE_COUNT = re.compile(r"^(?P<n>" + _NUM + r")\s+words?\s*[.!]*$", re.I)
_WORD_AGAIN = re.compile(r"^(?:ugh\s+|and\s+)?(?P<w>[A-Za-z][A-Za-z-]{4,})\s+again\s*[.!]*$", re.I)
_AGAIN_SKIP = frozenset(
    ["thanks", "sorry", "please", "again", "really", "maybe", "still", "stuff", "things", "sentence", "draft", "email"]
)


def _bare_count(s: str, prev: str) -> list[Structured]:
    """ "80 words." said to a draft that is longer than that: a word limit."""
    m = _BARE_COUNT.match(s)
    if m is None:
        return []
    n = _num(m.group("n"))
    if n < 10 or len(prev.split()) <= n * 1.2:
        return []
    return [Structured("limit", "limit:words", limit_rule(n, "words"), str(n))]


def _word_again(s: str, prev: str) -> list[Structured]:
    """ "seamless again.": a single word of the draft that the user has complained about before, a ban."""
    m = _WORD_AGAIN.match(s)
    if m is None or m.group("w").lower() in _AGAIN_SKIP or not _in_text(m.group("w"), prev):
        return []
    return [Structured("ban", "", ban_rule(m.group("w")), m.group("w"), False)]


_CHANGE_CUE = re.compile(
    r",?\s*(?<!\bsay )(?<!\buse )(?<!\bwrite )(?<!\bsaying )(?<!\busing )(?<!\bwith )(?<!\bword )(?<!\bphrase )(?<!['\"\u2018\u201c])"
    r"\b(?:from now on|going forward|from here on|henceforth)\b|\s+now(?=\s*(?:please|pls|thanks)?\s*[.!]*$)",
    re.I,
)
_CAN_USE_N = re.compile(
    r"^you\s+(?:can|may|could)\s+(?:use|have|put)\s+(?:up\s+to\s+|just\s+|only\s+)?(?=(?:one|two|three|four|five|a\s+single|\d+)\s+\w)",
    re.I,
)  # "You can use one exclamation mark": a limit of one
_LIFT_NOUN = r"(?:words?|emojis?|emoticons?|hashtags?|exclamation(?:\s+(?:marks?|points?))?|bullets?)"
_LIMIT_LIFT = re.compile(
    rf"\bno\s+(?P<u>{_LIFT_NOUN})(?:\s+count)?\s+(?:limit|cap|maximum|max)\b(?:\s+(?:any\s?more|now|at all))?|"
    rf"\b(?:drop|lift|forget|scrap|remove)\s+the\s+(?P<v>{_LIFT_NOUN})\s+(?:limit|cap|maximum|max)\b|"
    rf"\b(?:feel free|you can|you may|you're free)\s+(?:to\s+)?use\s+(?:as many\s+)?(?P<w>emojis?|hashtags?|exclamation(?:\s+(?:marks?|points?))?)\b[^.]*?\b(?:now|again|any\s?more)\b|"
    rf"\b(?:feel free|you can|you may)\s+(?:to\s+)?use\s+(?P<x>emojis?|hashtags?|exclamation(?:\s+(?:marks?|points?))?)\s*[.!]*$|"
    rf"\b(?:go ahead and|happy for you to|happy to let you|i(?:'m| am) happy for you to)\s+use\s+(?P<y>emojis?|hashtags?|exclamation(?:\s+(?:marks?|points?))?)\b|"
    rf"\b(?P<z>emojis?|hashtags?|exclamation(?:\s+(?:marks?|points?))?)\s+(?:is|are)\s+(?:fine|ok|okay|allowed|good|back)\s+(?:now|again)\b|"
    rf"\b(?:you can|feel free to|happy for you to|go ahead and)\s+go\s+(?:over|past|beyond)\s+the\s+(?P<k>word)\s+(?:limit|count)\b|"
    rf"\bthe\s+(?P<l>word|emoji|hashtag)\s+(?:limit|cap)\s+(?:is|can be)\s+(?:fine to drop|gone|lifted|dropped)\b",
    re.I,
)
_X = r"(?:['\"\u2018\u201c](?P<q>[^'\"\u2019\u201d]{2,40})['\"\u2019\u201d]|(?P<b>[A-Za-z][\w-]*(?:\s+[A-Za-z][\w-]*){0,2}?))"
_WORD_LIFTS = tuple(
    re.compile(p, re.I)
    for p in (
        r"\b(?:i|we)(?:'ve| have)?\s+no\s+longer\s+(?:mind|avoid|ban|object\s+to|need\s+to\s+avoid|worry\s+about|care\s+about)"
        rf"(?:\s+(?:the\s+word|saying|using))?\s+{_X}(?=\s*(?:[,.;!]|$|\s(?:so|and|any|now|again)\b))",
        rf"\b(?:you|u)\s+(?:can|may)\s+(?:now\s+)?(?:use|say|write)\s+{_X}\s+again\b",
        rf"\bfeel\s+free\s+to\s+(?:use|say|write)\s+{_X}(?=\s*(?:[,.;!]|$|\s(?:now|again|when|if)\b))",
        rf"^{_X}\s+is\s+(?:fine|ok|okay|allowed|back|good)\s+(?:now|again)\b",
        rf"\b(?:go ahead and|happy for you to|i(?:'m| am) happy for you to|happy to let you)\s+(?:use|say|write)\s+{_X}(?=\s*(?:[,.;!]|$|\s(?:again|now|when|if)\b))",
        rf"\b(?:stop\s+avoiding|lift\s+the\s+ban\s+on|drop\s+the\s+(?:rule|ban)\s+(?:about|on))\s+{_X}",
    )
)
_NOT_A_WORD = {"that", "this", "it", "them", "those", "these", "everything", "all", "anything", "something"}


# What a "lifted" thing is when it names an axis, not a word: "Being formal is fine again", "Using I is fine now".
_AXIS_SUBJECT = re.compile(
    r"\b(?:formal\w*|informal|casual|tone|register|spell\w*|british|american|first\s+person|person|we|sentences?|"
    r"emojis?|hashtags?|exclamation\w*|bullets?)\b|^(?:using\s+|being\s+|writing\s+(?:in\s+)?)?(?:i|we)$",
    re.I,
)


def lift_rule(s: str) -> list[Structured]:
    """A rule taken back: "I no longer mind 'raw'", "you can use 'raw' again", "no word limit any more". It is a newer
    rule on the same axis as the one it lifts (a ban, a limit), never support for it."""
    s = " ".join(s.split())
    if (m := _LIMIT_LIFT.search(s)) is not None:
        u = canon_unit(
            next(g for g in m.groups() if g and g.lower() not in ("any more", "anymore", "now", "at all", "anymore"))
        )
        noun = {"words": "word", "emojis": "emoji", "hashtags": "hashtag"}.get(u, u)
        return [Structured("limit", f"limit:{u}", f"No {noun} limit.", "none")]
    for rx in _WORD_LIFTS:
        if (m := rx.search(s)) is not None:
            x = (m.group("q") or m.group("b") or "").strip(" .,!")
            if (
                len(x) >= 3
                and x.lower() not in _NOT_A_WORD
                and x.split()[0].lower()
                not in _NOT_A_WORD | {"the", "a", "an", "my", "your", "our", "its", "some", "any"}
                and not _AXIS_SUBJECT.search(x)
            ):
                return [Structured("lift", "", f"You may use '{x}' again.", x)]
    return []


def negated_lift(s: str) -> bool:
    """A sentence such as "don't say you may use it again" is no lifting."""
    return bool(re.match(r"^(?:don'?t|do not|never)\b", s.strip(), re.I))


def is_lift(text: str) -> bool:
    """True for the rule a taking-back becomes ("You may use 'raw' again.", "No word limit."): nothing to build."""
    return any(r.kind == "lift" or (r.kind == "limit" and r.value == "none") for r in structured_rules(text))


_LIFT_TEXT = re.compile(r"^You may use '(?P<x>.+)' again\.$")
_LIMIT_LIFT_TEXT = re.compile(r"^No (?P<n>[a-z ]+?) limit\.$")


_STOP_OPENING = re.compile(
    r"^(?:stop|quit)\s+(?:opening|starting|beginning)\s+(?:\w+\s+)?with\s+(?:['\"‘“](?P<a>[^'\"’”]+)['\"’”]|(?P<a2>[\w' ]+?))\s*[,;]?\s*"
    r"(?:and\s+)?(?:just|only|instead\s+(?:use\s+)?|use|open\s+with|start\s+with)\s+(?:['\"‘“](?P<b>[^'\"’”]+)['\"’”]|(?P<b2>[\w' ]+?))\s*[.!]*$",
    re.I,
)


# "Never say dazzling, not now and not ever.": the tail is a time, not a replacement word
_NOT_NOW_TAIL = re.compile(
    r",?\s+not\s+(?:now|ever|ever\s+again|again|always|even\s+once|today)(?:\s+and\s+not\s+(?:now|ever|ever\s+again|again|even\s+once))*(?P<end>\s*[.!]*)$",
    re.I,
)


def structured_rules(
    sentence: str, in_ban: bool = False, prev: str = "", context: bool = False, turn: str = ""
) -> list[Structured]:
    """The structured rules a clause states (possibly several: one per banned phrase), or [].

    `prev` is the draft the clause answers (it settles shapes like "guides not instructors" and a bare
    "no adventure of a lifetime"); `context` says the same turn already states other rules; `turn` is what the same turn said before this
    clause (it names the thing a bare "max 2 please" counts, or the words "both of those words" mean)."""
    s = strip_fillers(" ".join(sentence.split()))
    s = _POLITE_START.sub("", s).strip()
    s = _NOT_NOW_TAIL.sub(lambda m: m.group("end"), s)
    if (lifted := lift_rule(s)) and not negated_lift(s):
        return lifted
    if (c := _CHANGE_CUE.sub("", s).strip(" ,")) != s and len(c.split()) >= 2:
        s = c  # "it's we from now on, not I" is "it's we, not I": the cue says the rule is for good, not what it is
    if (lifted := lift_rule(s)) and not negated_lift(s):
        return lifted
    s = _CAN_USE_N.sub("Use at most ", s)
    if (st := _STOP_OPENING.match(s)) is not None:
        a, b = st.group("a") or st.group("a2"), st.group("b") or st.group("b2")
        return [
            Structured("greeting", "greeting", f"Open with '{b[:1].upper() + b[1:]}'.", b[:1].upper() + b[1:]),
            Structured(
                "opener", "", f"Never open with '{a[:1].upper() + a[1:]}'.", f"open with:{a[:1].upper() + a[1:]}"
            ),
        ]
    if _REPL_WRONG.match(s) and (rep := _replace(s, prev)):
        return rep  # "Customers is wrong, it is clients": the ", it is ..." is the rule, not a reason
    if _COMPANY_SPELLING.search(s) and (sp := _spelling(s)):
        return sp  # "We're a US company so optimized and favorite": the clause before "so" is the rule
    if (rf := _REASON_FIRST.match(s)) is not None:
        if rf.group("r").strip(" .!").lower() == "we":
            return _person("so we")  # "I've got a team now so we": the person change is what follows the reason
        s = rf.group("r")
    if _JUSTIFY_HEAD.search(s) and (j := _JUSTIFY.sub("", s)) != s and len(j.split()) >= 2:
        s = j
    s = _SHORTHAND_WITH.sub("with ", s)
    s = _START_ALWAYS.sub(lambda m: m.group(1) + " with", s)
    if not s or suspends(s):
        return []
    if (got := _bare_count(s, prev)) or (got := _word_again(s, prev)):
        return got
    if got := _please_not(" ".join(sentence.split()), prev):
        return got
    if got := _bare_not_word(s, prev):
        return got
    if not re.search(r"\bsign", s, re.I):
        s = _REASON_TAIL.sub("", s).strip()
    for fn in (_signoff, _greeting, lambda x: _limit(x, turn), _spelling, _person):
        got = fn(s)
        if got:
            return got
    got = _format(s) or _style(s)
    if got:
        return got
    return _bans(s, in_ban, prev, context, turn)


def identity(text: str) -> str | None:
    """A stable identity for a rule that is exactly one structured rule, else None."""
    got = structured_rules(text)
    greeting = [r for r in got if r.kind == "greeting"]
    if len(got) > 1 and len(greeting) == 1 and all(r.kind in ("greeting", "opener") for r in got):
        got = greeting  # "Open with 'Hiya', not 'Dear'" and "Open with 'Hiya'" state the same greeting
    if len(got) != 1:
        return None
    r = got[0]
    if r.kind == "ban":
        return "ban:" + ban_key(r.value)
    if r.kind == "signoff":
        return "signoff:" + " ".join(r.value.lower().split())
    return f"{r.group or r.kind}:{' '.join(r.value.lower().split())}"


_INFORMAL = re.compile(
    r"\b(?:less formal|too formal|more casual|more informal|chattier|too corporate|too stiff|stuffy|relaxed|"
    r"conversational|less corporate|less stiff|chill|laid[- ]back|super corporate|so corporate|very corporate)\b",
    re.I,
)
_FORMAL = re.compile(
    r"\b(?:more formal|more professional|too casual|too chatty|too informal|more polished|less casual|less chatty)\b",
    re.I,
)


_COUNTED_NOUNS = ("emojis", "exclamation marks", "hashtags")


_TONE_LENGTH = re.compile(
    r"^(?:avoid being too (?:long|short|wordy|brief|lengthy|verbose)|make it (?:shorter|longer|more concise|briefer|tighter))\.?$",
    re.I,
)


def conflict_key(text: str) -> tuple[str, str] | None:
    """(group, value) for rules that contradict each other when their values differ: spelling variant, person,
    greeting, length and count limits, formality. "No emojis" is the limit "0 emojis", so it conflicts with
    "at most 1 emoji". A rule in one scope must not be promoted over another scope's value."""
    got = structured_rules(text)
    if len(got) == 1:
        r = got[0]
        if r.kind in ("spelling", "person", "greeting", "limit"):
            return r.group or r.kind, r.value.lower()
        if r.kind == "format":
            for noun in _COUNTED_NOUNS:
                if r.value == noun or r.value.startswith(noun + " "):
                    return f"limit:{noun}", "0"
    if _TONE_LENGTH.match(text.strip()):
        return "limit:words", "tone"  # "too long" is about the length that a scope's own word limit sets
    if _INFORMAL.search(text) and not _FORMAL.search(text):
        return "formality", "informal"
    if _FORMAL.search(text) and not _INFORMAL.search(text):
        return "formality", "formal"
    return None


def kind_of(text: str) -> tuple[str, str]:
    """(kind, parameter group) of a rule text; ("free", "") for ordinary tone rules."""
    got = structured_rules(text)
    if got:
        return got[0].kind, got[0].group
    return "free", ""


# ---------------------------------------------------------------- sign-off lines inside drafts

_SIGNOFF_LINE = re.compile(
    r"^\s*(?:thanks|thank you|many thanks|cheers|best|kind regards|warm regards|best regards|regards|"
    r"best wishes|warm wishes|warmest wishes|warmest regards|yours (?:sincerely|faithfully)|all the best|"
    r"sincerely|speak soon|talk soon|take care)\b[ ,!.]*(?:[\w&'\[\]-]+(?: [\w&'\[\]-]+){0,3})?[.!]?\s*$",
    re.I,
)
_SIGNOFF_TAIL = re.compile(
    r"(?:^|(?<=[.!?]))\s*(?i:thanks|thank you|many thanks|cheers|best|kind regards|warm regards|best regards|"
    r"regards|best wishes|warm wishes|warmest wishes|yours (?:sincerely|faithfully)|all the best|sincerely),"
    r"?\s+[A-Z][\w&'\[\]-]*(?:\s+[A-Z][\w&'\[\]-]*){0,2}[.!]?\s*(?:\.\.\.)?$"
)


_CONNECTORS = {"the", "and", "of", "&", "de", "van", "von", "la", "le", "da", "di", "el"}


def _capitalised(word: str) -> bool:
    w = word.strip(".,;:!'\"()[]")
    return bool(w) and w[0].isupper()


def _name_line(line: str) -> bool:
    """A closing name or team line: one to four capitalised words ("Sam", "Jo Arden-Pike", "The Example team")."""
    words = line.strip().rstrip(".,!").split()
    if not 1 <= len(words) <= 4 or any(c in line for c in "?:;"):
        return False
    if words[-1].lower() in ("team", "crew", "studio", "bakery", "workshop") and (
        _capitalised(words[0]) or words[0].lower() == "the"
    ):
        return all(_capitalised(w) or w.lower() in _CONNECTORS or w == words[-1] for w in words)
    return all(_capitalised(w) or w.lower() in _CONNECTORS for w in words) and _capitalised(words[0])


def _valediction(line: str) -> bool:
    """A short closing phrase: "Cheers,", "Good luck,", "Kind regards, Jo Arden-Pike"."""
    t = line.strip()
    words = t.split()
    if not 1 <= len(words) <= 7 or not _capitalised(words[0]) or any(c in t for c in "?:;"):
        return False
    if t.endswith(","):
        return len(words) <= 4
    if "," in t:
        head, _, tail = t.rpartition(",")
        return len(head.split()) <= 4 and _name_line(tail.strip())
    return False


def strip_signoff(text: str) -> str:
    """Remove a closing valediction and name or team line (the last one or two lines of a draft) so examples carry
    none. Nothing here knows a list of sign-off words: a closing is recognised by its shape, a short last paragraph
    made of a capitalised phrase with a comma and/or a name, in any script that has capital letters."""
    lines = text.rstrip().split("\n")
    for _ in range(3):
        if sum(1 for ln in lines if ln.strip()) <= 2:
            break  # keep the greeting and at least one line of body
        last = lines[-1].strip()
        prev = lines[-2].strip()
        if (
            (_SIGNOFF_LINE.match(last) and (last.endswith(",") or "," in last or not last.endswith(".")))
            or _valediction(last)
            or _name_line(last)
            and (prev == "" or (prev.endswith(",") and len(prev.split()) <= 4))
            and len(lines) > 2
            or _name_line(last)
            and prev.endswith(",")
            and len(prev.split()) <= 4
        ):
            pass
        else:
            break
        lines.pop()
        while lines and not lines[-1].strip():
            lines.pop()
        if (
            lines
            and lines[-1].strip().endswith(",")
            and len(lines[-1].split()) <= 4
            and _capitalised(lines[-1].split()[0])
        ):
            lines.pop()  # the valediction above a name line ("Best," / "Sam")
            while lines and not lines[-1].strip():
                lines.pop()
    return "\n".join(lines)


def ends_with_closing(text: str) -> bool:
    """True when whitespace-collapsed text ends in a valediction and/or a name: "... soon. Good luck, Sam"."""
    words = " ".join(text.split()).split(" ")[-9:]
    if words and words[-1].lower() in ("team", "crew") and len(words) > 3:
        start = len(words) - 1
        while start > 0 and not words[start - 1].endswith((".", "!", "?", ",")) and len(words) - start < 4:
            start -= 1
        if _name_line(" ".join(words[start:])):
            return True
    for i in range(len(words) - 1, -1, -1):
        if words[i].endswith(",") and i > 0 or (words[i].endswith(",") and i == 0 and len(words) > 1):
            head = " ".join(words[max(0, i - 3) : i + 1])
            before = words[i - 1] if i > 0 else ""
            start = i
            while start > 0 and not words[start - 1].endswith((".", "!", "?")) and i - start < 3:
                start -= 1
            valediction = _valediction(" ".join(words[start : i + 1]))
            tail = " ".join(words[i + 1 :])
            if (valediction or head) and tail and _name_line(tail) and (valediction or not before.endswith(".")):
                return valediction or _valediction(head)
            if valediction and not tail:
                return True
    return False


def has_signoff(text: str) -> bool:
    """True if the (possibly whitespace-collapsed or truncated) text ends with a sign-off."""
    t = " ".join(text.split())
    return bool(_SIGNOFF_TAIL.search(t)) or any(_SIGNOFF_LINE.match(x) for x in text.split("\n")[1:])
