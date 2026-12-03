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
_REASON_TAIL = re.compile(
    r",\s+(?:is|it'?s|its|this|that|because|since|we|i(?!\s+(?:hate|loathe|can'?t stand|am sick|'?m sick))|they|she|he|as|so|which|cos)\b.*$",
    re.I,
)
_FILLER_START = re.compile(
    r"^(?:(?:no|nope|nah)(?=[,.!:;—-])|(?:and|also|plus|but|please|ugh|argh|hmm+|ok|okay|so|now|"
    r"actually|just|yes|yeah|oh|well|right|sorry)\b)[,.!:;\s—-]*",
    re.I,
)
_TAIL_OK = re.compile(
    r"^(?:[\s,;.!]|please|pls|plz|ever|again|at all|anywhere|everywhere|thanks|thank you|always|whatsoever|from now on|"
    r"either|too|remember|here|for me|"
    r"in future|going forward)*$",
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
    t = tok.lower()
    return int(t) if t.isdigit() else _NUMWORDS[t]


def strip_fillers(s: str) -> str:
    for _ in range(5):
        t = _FILLER_START.sub("", s)
        if t == s:
            break
        s = t
    return s.strip()


# ---------------------------------------------------------------- banned words and phrases

_BAN_HEAD = re.compile(
    r"\b(?:don'?t|do not|dont|never|stop|avoid|no|drop|cut|lose|skip|ditch|remove|delete|again with|"
    r"enough with|not keen on|ban|scrap|hate|hating|(?:i'?d\s+)?rather you (?:didn'?t|did not|wouldn'?t)|can'?t stand|cannot stand|sick of|tired of|loathe)\b",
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
_SAY_UNQUOTED = re.compile(
    r"\b(?:(?:can'?t stand|cannot stand|sick of|tired of|loathe)(?:\s+the\s+(?:words?|phrases?))?|"
    r"(?:don'?t|do not|dont|never|stop|avoid|quit)\s+(?:ever\s+)?(?:say|saying|use|using|write|writing|type|typing|call us|call it|describe us as|describe it as)|"
    r"(?:stop|quit|enough)\s+with)\s+"
    r"(?P<p>.+)$",
    re.I,
)
_NOT_PHRASE_START = re.compile(r"^(?:a|an|the|your|my|our|some|any|more|less|too|so|being|sounding)\b", re.I)


_INTERJ = re.compile(
    r"(?:\s+(?:omg|lol|lmao|haha|ugh|argh|pls|plz|please|thanks|tbh|honestly|seriously|ffs|ok|okay|ever|again))+$", re.I
)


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


def _stem(w: str) -> str:
    """Light normalisation so that 'circle back' and 'circling back' are one ban: no real stemmer."""
    for suf in ("ing", "ed", "es", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 4 and not w.endswith("ss"):
            w = w[: -len(suf)]
            break
    return w[:-1] if w.endswith("e") and len(w) > 4 else w


def ban_rule(phrase: str) -> str:
    return f"Never use '{clean_phrase(phrase)}'."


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
    r"nobody|everyone|everybody)\b",
    re.I,
)
_STOP_ITEM = re.compile(
    r"^(?:worr(?:y|ies)|problem|changes?|need|thanks|rush|idea|way|more|less|better|worse|good|bad|"
    r"contractions|slang|passive|passive voice)$",
    re.I,
)


def _items(body: str) -> list[str] | None:
    """Split a bare list ("touch base and synergy") into phrases, or None if any item looks like a clause."""
    quoted = [clean_phrase(next(g for g in q.groups() if g)) for q in QUOTE_RE.finditer(body)]
    if quoted:
        return [p for p in quoted if p and len(p.split()) <= 8]
    body = re.split(r"[.!?;]|,\s+(?:i|we|it|that|they|nobody|everyone|she|he|because)\b", body)[0]
    body = re.sub(r",\s*(?:ever|please|again|at all|ok)\b", "", body, flags=re.I)
    body = re.sub(
        r"\s+(?:here|anywhere|everywhere|again|ever|please|pls|plz|any ?more|at all|like always|as always|"
        r"as usual|ok|either|too|remember|for me|for us)\b.*$",
        "",
        body,
        flags=re.I,
    )
    out: list[str] = []
    for part in re.split(r",\s*(?:and\s+|or\s+)?|\s+(?:and|or|nor)\s+", body):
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


def _postfix_bans(s: str) -> list[str]:
    m = _POSTFIX.match(s) or _PREFIX_BAN.match(s)
    if not m:
        return []
    subj = strip_fillers(m.group("subj"))
    got = _items(subj)
    return got or []


_WORDQ = r"(?:['\"‘“][^'\"’”]{2,40}['\"’”]|[A-Za-z][\w'-]*(?:\s+[A-Za-z][\w'-]*){0,4})"
_REPL_A = re.compile(
    rf"(?:don'?t|do not|dont|never|stop|avoid)\s+(?:ever\s+)?(?:using|use|say|saying|write|writing)\s+(?P<x>{_WORDQ})\s*[,;:]?\s*"
    rf"(?:and\s+|but\s+)?(?:instead\s+)?(?:use|say|write|go with)\s+(?P<y>{_WORDQ})(?:\s+instead)?\s*[.!]*$",
    re.I,
)
_REPL_B = re.compile(
    rf"^(?:use|say|write)\s+(?P<y>{_WORDQ})\s+(?:instead of|rather than|not|and not|over)\s+(?P<x>{_WORDQ})\s*[.!]*$",
    re.I,
)
_REPL_C = re.compile(rf"^instead of\s+(?P<x>{_WORDQ})\s*,?\s*(?:use|say|write)\s+(?P<y>{_WORDQ})\s*[.!]*$", re.I)
_NOT_WORD = re.compile(
    r"\d|\b(?:monday|tuesday|wednesday|thursday|friday|saturday|sunday|january|february|march|april|may|june|july|"
    r"august|september|october|november|december|today|tomorrow|yesterday)\b",
    re.I,
)


def _replace(s: str) -> list[Structured]:
    """ "Don't write 'utilize', write 'use'" / "say 'tasty' instead of 'delectable'": a preferred wording, not a ban."""
    for pat in (_REPL_A, _REPL_B, _REPL_C):
        m = pat.search(s)
        if not m:
            continue
        x, y = clean_phrase(m.group("x")), clean_phrase(m.group("y"))
        if not x or not y or x.lower() == y.lower() or _NOT_WORD.search(x + " " + y):
            return []
        if _STOP_FIRST.match(x) or _STOP_FIRST.match(y):
            return []
        return [Structured("replace", "", f"Instead of '{x}', write '{y}'.", f"{x}>{y}")]
    return []


def _bans(s: str, in_ban: bool) -> list[Structured]:
    got = _replace(s)
    if got:
        return got
    listed = _postfix_bans(s) or _ban_list(s)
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
    phrases: list[str] = []
    om = re.search(r"\b(open|start|begin|lead|end|finish|close)\w*\s+(?:\w+\s+){0,2}with\b", s, re.I)
    opener = om is not None
    verb = "end with" if opener and om.group(1).lower() in ("end", "finish", "close") else "open with"
    sure = True
    if quoted and (head_ok or elliptical):
        phrases = quoted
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
            phrases = _items(m.group("p")) or []
            sure = len(phrases) == 1 and re.fullmatch(r"[A-Za-z][A-Za-z-]{3,}", phrases[0]) is not None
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
            if opener and len(p.split()) <= 3 and not _REPLACE.search(s):
                out.append(Structured("opener", "", f"Never {verb} '{p}'.", f"{verb}:{p}", sure))
            else:
                out.append(Structured("ban", "", ban_rule(p), p, sure))
    return out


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
    r"\bsign(?:ing)?(?:[\s-]*(?:it\s+|them\s+)?off|\s+(?:it|them)(?=\s+(?:with|as)\b|\s+['\"‘“])|(?=\s+with\b))(?:\s+(?:(?-i:with)|as|using|is|must be|should be|has to be|needs to be|will be|to be)\b|\s*[:=-])?\s*(?P<v>.+)$",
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
_SIGNOFF_B = re.compile(r"^(?P<v>.+?)\s+as\s+(?:the\s+|my\s+|your\s+)?sign[\s-]*off\s*[.!]*$", re.I)
_SIGNOFF_C = re.compile(r"\b(?:end|close|finish)(?:ing)?\s+(?:\w+\s+){0,2}?with\s+(?P<v>.+)$", re.I)


def signoff_rule(value: str) -> str:
    return f"Sign off with '{value}'."


def _signoff(s: str) -> list[Structured]:
    if (m := _SIGNOFF_D.match(s)) is not None and _CLOSING.match(m.group("v")):
        return [Structured("signoff", "signoff", signoff_rule(m.group("v")), m.group("v"))]
    for pat in (_SIGNOFF_B, _SIGNOFF_A, _SIGNOFF_C):
        m = pat.search(s)
        if not m:
            continue
        is_neg = negated(s[: m.start("v")], r"sign(?:ing)?(?:[\s-]*(?:it\s+|them\s+)?off)?|end|close|finish")
        raw = re.sub(r"^[-:=\u2013\u2014]+\s*", "", m.group("v").strip())
        q = QUOTE_RE.search(raw)
        if q is not None and q.start() <= 12:
            v = clean_phrase(_QUOTED_TAIL.sub("", next(g for g in q.groups() if g)))
        else:
            v = clean_phrase(_VALUE_CUT.sub("", raw))
            v = clean_phrase(re.sub(r"\s+(?:not|rather than|instead of)\s+.*$", "", v, flags=re.I))
        v = re.sub(r"^(?:a\s+)?(?:simple\s+|plain\s+)?['\"‘“]|['\"’”]$", "", v).strip()
        v = re.sub(r"^(?:always|just|normally|usually|still)\s+(?=[A-Z])", "", v)
        if is_neg:  # "never sign off with 'Best'" is not "sign off with 'Best'": it is a ban on that closing
            if v and len(v.split()) <= 3:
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
_GREETING_WORD = re.compile(r"^(?:hi|hello|hey|hiya|dear|good (?:morning|afternoon)|morning|greetings)\b", re.I)


_GREETING_NOT = re.compile(
    r"^(?:use\s+|say\s+|start with\s+|open with\s+)?'?(?P<v>hi|hello|hey|hiya|good morning|morning)\b'?,?\s+"
    r"(?:and\s+)?not\s+'?(?P<n>dear|hello|hi|hey|hiya|to whom it may concern)\b'?\s*[.!]*$",
    re.I,
)


def _greeting(s: str) -> list[Structured]:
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
    v = clean_phrase(next(g for g in q.groups() if g)) if q else clean_phrase(raw[: neg.start()] if neg else raw)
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

_UNIT = r"(?P<u>words?|sentences?|lines?|paragraphs?|characters?|chars|bullets?|hashtags?|emojis?)"
_LIMIT_PRE = re.compile(
    r"(?:\b(?:keep|hold|stick|limit|cap)\s+(?:it|this|them|each\s+\w+|posts?|captions?|emails?|replies|messages?)"
    r"\s+(?:to|at|under|below|within)|\bcap(?:ped)?\s+(?:it\s+|them\s+)?(?:at|to)|\b(?:under|below|max(?:imum)?(?:\s+of)?|at most|no more than|within|"
    r"less than|fewer than|up to|limit(?:ed)?\s+to|capped\s+at|only))\s+(?P<n>" + _NUM + r")\s+" + _UNIT + r"\b",
    re.I,
)
_LIMIT_POST = re.compile(
    r"\b(?P<n>" + _NUM + r")\s+" + _UNIT + r"\s+(?:max(?:imum)?|at most|or (?:fewer|less)|tops|limit)\b", re.I
)
_LIMIT_TAIL = re.compile(
    r"\b(?P<u>hashtags?|emojis?)\b[^.!?]{0,20}?,\s*(?P<n>" + _NUM + r")\s+(?:max(?:imum)?|tops|or (?:fewer|less))\b",
    re.I,
)
_LIMIT_COLON = re.compile(
    r"\b(?P<u>hashtags?|emojis?)\s*[:=]\s*(?:max(?:imum)?\s*|at most\s*|up to\s*)?(?P<n>\d{1,2})\b", re.I
)
_LIMIT_BARE = re.compile(
    r"^(?P<n>" + _NUM + r")\s+(?P<u>hashtags?|emojis?)\s*(?:please|pls|plz|tops|only|max|,?\s*not\s+\w+)?\s*[.!]*$",
    re.I,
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


def _limit(s: str) -> list[Structured]:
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
        or _LIMIT_TAIL.search(s)
        or _LIMIT_BARE.search(s)
    )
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
    if negated(s[: m.start()], r"use|using|write|writing|spell|spelling|go|with"):
        v = "american" if v == "british" else "british"  # "don't use American spelling" means the other one
        return [Structured("spelling", "spelling", f"Use {v.capitalize()} spelling.", v, sure=False)]
    return [Structured("spelling", "spelling", f"Use {v.capitalize()} spelling.", v)]


_PERSON = re.compile(r"\b(first|second|third)[\s-]person(?:\s+(plural|singular))?\b", re.I)
_WE_NOT_I = re.compile(
    r"(?:\bwrite\s+(?:it\s+)?as\s+(?:we|us)\b|(?<![\w'])'?we'?\s*,?\s*(?:and\s+)?(?:not|never|instead of|rather than)\s*,?\s*'?I'?(?![\w'])"
    r"|\bsay\s+'?we'?\b)",
    re.I,
)
_I_NOT_WE = re.compile(
    r"(?:\b(?i:write)\s+(?:it\s+)?(?i:as)\s+(?:me|I)\b|(?<![\w'])'?I'?\s*,?\s*(?:and\s+)?(?:not|never|instead of|rather than)\s*,?\s*'?we'?(?![\w'])"
    r"|\b(?i:say)\s+'?I'?\s+not\b)",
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


_REPL_TAIL = re.compile(r"^\s*[,;]?\s*(?:and\s+)?(?:instead\s+)?(?:use|write|try|go with|say)\b.*$", re.I)


def _format(s: str) -> list[Structured]:
    m = _FORMAT.match(s)
    if not m or not (_TAIL_OK.match(m.group("rest")) or _REPL_TAIL.match(m.group("rest"))):
        return []
    noun = " ".join(m.group("n").lower().split())
    for pat, canon in _NOUN_CANON:
        if pat.search(noun):
            noun = canon
            break
    return [Structured("format", "", f"No {noun}.", noun)]


_STYLE: list[tuple[re.Pattern[str], str, str]] = [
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
            r"\b(?:use|put|write)\s+(?:it\s+)?(?:in\s+)?bullet(?:ed)?(?:\s+points?)?\s+for\s+(?:lists?|checklists?|steps)\b",
            re.I,
        ),
        "Use bullet points for lists.",
        "bullets for lists",
    ),
]


def _style(s: str) -> list[Structured]:
    for pat, text, value in _STYLE:
        if pat.search(s):
            return [Structured("format", f"style:{value}", text, value)]
    return []


# ---------------------------------------------------------------- public API


def structured_rules(sentence: str, in_ban: bool = False) -> list[Structured]:
    """The structured rules a clause states (possibly several: one per banned phrase), or []."""
    s = strip_fillers(" ".join(sentence.split()))
    if not s:
        return []
    if not re.search(r"\bsign", s, re.I):
        s = _REASON_TAIL.sub("", s).strip()
    for fn in (_signoff, _greeting, _limit, _spelling, _person):
        got = fn(s)
        if got:
            return got
    got = _format(s) or _style(s)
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


_INFORMAL = re.compile(
    r"\b(?:less formal|too formal|more casual|more informal|chattier|too corporate|too stiff|stuffy|relaxed|"
    r"conversational|less corporate|less stiff|chill|laid[- ]back|super corporate|so corporate|very corporate)\b",
    re.I,
)
_FORMAL = re.compile(
    r"\b(?:more formal|more professional|too casual|too chatty|too informal|more polished|less casual|less chatty)\b",
    re.I,
)


def conflict_key(text: str) -> tuple[str, str] | None:
    """(group, value) for rules that contradict each other when their values differ: spelling variant, person,
    greeting, length limits, formality. A rule in one scope must not be promoted over another scope's value."""
    got = structured_rules(text)
    if len(got) == 1 and got[0].kind in ("spelling", "person", "greeting", "limit"):
        return got[0].group or got[0].kind, got[0].value.lower()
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
