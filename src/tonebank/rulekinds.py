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

import re
from dataclasses import dataclass

QUOTE_RE = re.compile(
    r"\"([^\"]{2,80})\"|“([^”]{2,80})”|‘([^’]{2,80})’|"
    r"(?<![\w'])'(?=\S)([^']{2,80}?)(?<=\S)'(?!\w)"
)

_NUMWORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
    "ten": 10, "eleven": 11, "twelve": 12, "fifteen": 15, "twenty": 20, "thirty": 30, "forty": 40,
    "fifty": 50, "sixty": 60, "hundred": 100,
}  # fmt: skip
_NUM = r"(?:\d+|" + "|".join(_NUMWORDS) + r")"
_FILLER_START = re.compile(
    r"^(?:(?:no|nope|nah)(?=[,.!:;—-])|(?:and|also|plus|but|please|ugh|argh|hmm+|ok|okay|so|now|"
    r"actually|just|yes|yeah|oh|well|right|sorry)\b)[,.!:;\s—-]*",
    re.I,
)
_TAIL_OK = re.compile(
    r"^(?:[\s,;.!]|please|ever|again|at all|anywhere|thanks|thank you|always|whatsoever|from now on|"
    r"in future|going forward)*$",
    re.I,
)


@dataclass(frozen=True)
class Structured:
    kind: str  # ban | signoff | limit | spelling | person | format
    group: str  # parameter group: rules in one group with different values never merge; only one is built
    text: str  # canonical rule text
    value: str  # the parameter: the phrase, the sign-off line, the number, ...


def _num(tok: str) -> int:
    t = tok.lower()
    return int(t) if t.isdigit() else _NUMWORDS[t]


def _strip_fillers(s: str) -> str:
    for _ in range(5):
        t = _FILLER_START.sub("", s)
        if t == s:
            break
        s = t
    return s.strip()


# ---------------------------------------------------------------- banned words and phrases

_BAN_HEAD = re.compile(
    r"\b(?:don'?t|do not|dont|never|stop|avoid|no|drop|cut|lose|skip|ditch|remove|delete|again with|"
    r"enough with|not keen on|ban)\b",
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
_WORD_OF = re.compile(r"\b(?:the\s+)?(?:words?|phrases?|terms?)\s+(?P<p>[A-Za-z][\w'-]*)\b", re.I)
_NOT_PHRASE_START = re.compile(r"^(?:a|an|the|your|my|our|some|any|more|less|too|so|being|sounding)\b", re.I)


def clean_phrase(p: str) -> str:
    p = " ".join(p.split()).strip(" \t'\"‘’“”")
    return p.rstrip(".,;:!?").strip(" '\"‘’“”")


def ban_key(phrase: str) -> str:
    """Identity of a banned phrase: lower-case words, with known near-synonyms folded together."""
    flat = re.sub(r"[-‐-―]", " ", phrase.lower())
    for pat, family, _ in _ALIASES:
        if pat.search(flat):
            return f"~{family}"
    return " ".join(re.findall(r"[a-z0-9À-ɏ]+", flat))


def ban_rule(phrase: str) -> str:
    return f"Never use '{clean_phrase(phrase)}'."


_BAN_TEXT = re.compile(r"^Never use '(.+)'\.$")


def parse_ban(text: str) -> str | None:
    m = _BAN_TEXT.match(text.strip())
    return m.group(1) if m else None


_BANNED_LIST = re.compile(
    r"\b(?:banned|forbidden|blacklisted|prohibited)\s+(?:words?|phrases?|terms?)\s*(?:are|is)?\s*[:=-]?\s*(?P<l>.+)$|"
    r"\b(?:words?|phrases?)\s+(?:i|we)\s+(?:hate|dislike|never want(?: to see)?)\s*[:=-]\s*(?P<m>.+)$",
    re.I,
)


def _ban_list(s: str) -> list[str]:
    m = _BANNED_LIST.search(s)
    if not m:
        return []
    body = m.group("l") or m.group("m")
    quoted = [clean_phrase(next(g for g in q.groups() if g)) for q in QUOTE_RE.finditer(body)]
    parts = quoted or [clean_phrase(x) for x in re.split(r",|;|\s+(?:and|or)\s+|/", body)]
    return [p for p in parts if p and len(p.split()) <= 6]


def _bans(s: str, in_ban: bool) -> list[Structured]:
    listed = _ban_list(s)
    if listed:
        return [Structured("ban", "", ban_rule(p), p) for p in dict.fromkeys(listed)]
    if _REPLACE.search(s):
        return []
    quoted = [clean_phrase(next(g for g in m.groups() if g)) for m in QUOTE_RE.finditer(s)]
    quoted = [q for q in quoted if q and len(q.split()) <= 10]
    first_q = QUOTE_RE.search(s)
    head_ok = bool(_BAN_HEAD.search(s[: first_q.start()])) if first_q else bool(_BAN_HEAD.search(s))
    elliptical = in_ban and re.match(r"^(?:or|and|nor|plus)\b", s, re.I) is not None
    phrases: list[str] = []
    if quoted and (head_ok or elliptical):
        phrases = quoted
    elif _BAN_HEAD.search(s):
        if (m := _OPENER.search(s)) is not None:
            p = clean_phrase(m.group("p"))
            if p and len(p.split()) <= 8 and (not _NOT_PHRASE_START.match(p) or _ALIAS_HINT.search(p)):
                phrases = [p]
        elif (m := _WORD_OF.search(s)) is not None:
            phrases = [clean_phrase(m.group("p"))]
        if not phrases:
            flat = re.sub(r"[-‐-―]", " ", s)
            for pat, _family, default in _ALIASES:
                if pat.search(flat) and not re.search(r"\b(?:every|each|all)\s+\w+\s+(?:email|message)\b", s, re.I):
                    phrases = [default]
                    break
    out: list[Structured] = []
    seen: set[str] = set()
    for p in phrases:
        k = ban_key(p)
        if p and k not in seen:
            seen.add(k)
            out.append(Structured("ban", "", ban_rule(p), p))
    return out


# ---------------------------------------------------------------- sign-offs

_CLOSING = re.compile(
    r"^(?:thanks|thank you|many thanks|cheers|best|kind|warm|warmest|regards|yours|all the best|sincerely|"
    r"speak soon|talk soon|ta|take care|with thanks|respectfully|cordially|bye|love)\b",
    re.I,
)
_SIGNOFF_A = re.compile(r"\bsign(?:ing)?[\s-]*off(?:\s+(?:with|as|using|is)\b|\s*[:=-])?\s*(?P<v>.+)$", re.I)
_SIGNOFF_B = re.compile(r"^(?P<v>.+?)\s+as\s+(?:the\s+|my\s+|your\s+)?sign[\s-]*off\s*[.!]*$", re.I)
_SIGNOFF_C = re.compile(r"\b(?:end|close|finish)(?:ing)?\s+(?:\w+\s+){0,2}?with\s+(?P<v>.+)$", re.I)


def signoff_rule(value: str) -> str:
    return f"Sign off with '{value}'."


def _signoff(s: str) -> list[Structured]:
    for pat in (_SIGNOFF_B, _SIGNOFF_A, _SIGNOFF_C):
        m = pat.search(s)
        if not m:
            continue
        v = clean_phrase(re.sub(r"\s*(?:please|every time|each time)\s*[.!]*$", "", m.group("v"), flags=re.I))
        v = re.sub(r"^(?:a\s+)?(?:simple\s+|plain\s+)?['\"‘“]|['\"’”]$", "", v).strip()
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
_GREETING_WORD = re.compile(r"^(?:hi|hello|hey|hiya|dear|good (?:morning|afternoon)|morning|greetings)\b", re.I)


def _greeting(s: str) -> list[Structured]:
    m = _GREETING.search(s)
    if not m:
        return []
    q = QUOTE_RE.search(m.group("v"))
    v = clean_phrase(next(g for g in q.groups() if g)) if q else clean_phrase(m.group("v"))
    if _GREETING_WORD.match(v) and len(v.split()) <= 6:
        return [Structured("greeting", "greeting", f"Open with '{v}'.", v)]
    return []


# ---------------------------------------------------------------- limits, spelling, person, formatting

_UNIT = r"(?P<u>words?|sentences?|lines?|paragraphs?|characters?|chars|bullets?|hashtags?|emojis?)"
_LIMIT_PRE = re.compile(
    r"(?:\b(?:keep|hold|stick|limit|cap)\s+(?:it|this|them|each\s+\w+|posts?|captions?|emails?|replies|messages?)"
    r"\s+(?:to|at|under|below|within)|\b(?:under|below|max(?:imum)?(?:\s+of)?|at most|no more than|within|"
    r"less than|fewer than|up to|limit(?:ed)?\s+to|capped\s+at|only))\s+(?P<n>" + _NUM + r")\s+" + _UNIT + r"\b",
    re.I,
)
_LIMIT_POST = re.compile(
    r"\b(?P<n>" + _NUM + r")\s+" + _UNIT + r"\s+(?:max(?:imum)?|at most|or (?:fewer|less)|tops|limit)\b", re.I
)
_LIMIT_COLON = re.compile(
    r"\b(?P<u>hashtags?|emojis?)\s*[:=]\s*(?:max(?:imum)?\s*|at most\s*|up to\s*)?(?P<n>\d{1,2})\b", re.I
)
_UNIT_PLURAL = {
    "word": "words", "sentence": "sentences", "line": "lines", "paragraph": "paragraphs",
    "character": "characters", "char": "characters", "bullet": "bullets", "hashtag": "hashtags", "emoji": "emojis",
}  # fmt: skip


def limit_rule(n: int, unit: str) -> str:
    u = _UNIT_PLURAL.get(unit.lower().rstrip("s"), unit.lower())
    word = u if n != 1 else u[:-1]
    if u == "sentences":
        return f"Keep it to {n} {word}."
    if u in ("hashtags", "emojis"):
        return f"Use at most {n} {word}."
    return f"Keep it under {n} {word}."


def _limit(s: str) -> list[Structured]:
    m = _LIMIT_PRE.search(s) or _LIMIT_POST.search(s) or _LIMIT_COLON.search(s)
    if not m:
        return []
    n = _num(m.group("n"))
    u = _UNIT_PLURAL.get(m.group("u").lower().rstrip("s"), m.group("u").lower())
    return [Structured("limit", f"limit:{u}", limit_rule(n, u), str(n))]


_SPELL = re.compile(
    r"\b(?P<v>british|uk|american|(?-i:US))\b(?:\s+english)?\s+spell(?:ing|ings)?\b|"
    r"\bspell(?:ing)?\s+(?:it\s+|things\s+)?(?:in\s+|the\s+)?(?P<w>british|american|uk)\b|"
    r"\b(?P<x>british|american|uk|(?-i:US))\s+english\b",
    re.I,
)


def _spelling(s: str) -> list[Structured]:
    m = _SPELL.search(s)
    if not m:
        return []
    v = (m.group("v") or m.group("w") or m.group("x")).lower()
    v = "british" if v in ("british", "uk") else "american"
    return [Structured("spelling", "spelling", f"Use {v.capitalize()} spelling.", v)]


_PERSON = re.compile(r"\b(first|second|third)[\s-]person\b", re.I)


def _person(s: str) -> list[Structured]:
    m = _PERSON.search(s)
    if not m or not re.search(r"\b(?:write|writing|speak|use|keep|in|from|as)\b", s, re.I):
        return []
    v = m.group(1).lower()
    return [Structured("person", "person", f"Write in the {v} person.", v)]


NOX_NOUN = (
    r"(?:emojis?|emoticons?|exclamation(?:\s+marks?|\s+points?)?|exclamations|em[\s-]?dash(?:es)?|"
    r"dashes|jargon|buzzwords?|hashtags?|bullet(?:\s+points?|s)?|headings?|headers?|bold|italics|"
    r"caps|all caps|ellipsis|ellipses|filler|fluff|preamble|intro(?:duction)?|apolog(?:y|ies)|"
    r"pleasantries|small talk|sign-?off|greeting|salutation|disclaimers?|caveats?|hedging|adverbs|"
    r"clich[eé]s?|idioms?|puns?|slang|contractions|abbreviations|acronyms|semicolons|colons|"
    r"parentheses|brackets|quotes|quotation marks)"
)
_FORMAT = re.compile(
    r"^(?:(?:no|without|skip|lose|cut|ditch|drop|remove|delete)|(?:do not|don'?t|never|avoid|stop)"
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


def _format(s: str) -> list[Structured]:
    m = _FORMAT.match(s)
    if not m or not _TAIL_OK.match(m.group("rest")):
        return []
    noun = " ".join(m.group("n").lower().split())
    for pat, canon in _NOUN_CANON:
        if pat.search(noun):
            noun = canon
            break
    return [Structured("format", "", f"No {noun}.", noun)]


# ---------------------------------------------------------------- public API


def structured_rules(sentence: str, in_ban: bool = False) -> list[Structured]:
    """The structured rules a clause states (possibly several: one per banned phrase), or []."""
    s = _strip_fillers(" ".join(sentence.split()))
    if not s:
        return []
    for fn in (_signoff, _greeting, _limit, _spelling, _person):
        got = fn(s)
        if got:
            return got
    got = _format(s)
    if got:
        return got
    return _bans(s, in_ban)


def identity(text: str) -> str | None:
    """A stable identity for a rule that is exactly one structured rule, else None."""
    got = structured_rules(text)
    if len(got) != 1:
        return None
    r = got[0]
    if r.kind == "ban":
        return "ban:" + ban_key(r.value)
    if r.kind == "signoff":
        return "signoff:" + " ".join(r.value.lower().split())
    return f"{r.group or r.kind}:{' '.join(r.value.lower().split())}"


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


def strip_signoff(text: str) -> str:
    """Remove a closing sign-off (the last one or two lines of a draft) so examples carry none."""
    lines = text.rstrip().split("\n")
    for _ in range(2):
        if len(lines) > 1 and _SIGNOFF_LINE.match(lines[-1]):
            lines.pop()
            while lines and not lines[-1].strip():
                lines.pop()
    return "\n".join(lines)


def has_signoff(text: str) -> bool:
    """True if the (possibly whitespace-collapsed or truncated) text ends with a sign-off."""
    t = " ".join(text.split())
    return bool(_SIGNOFF_TAIL.search(t)) or any(_SIGNOFF_LINE.match(x) for x in text.split("\n")[1:])
