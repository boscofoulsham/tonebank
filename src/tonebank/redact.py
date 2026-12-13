"""PII redaction applied to everything tonebank writes (rules, titles, examples)."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable

from .textfold import ascii_letters

MAX_REDACT_CHARS = 10_000  # callers pass sentences, titles and short snippets; longer input is cut, not scanned

# Redaction has two parts with different promises.
#
# 1. The names you list (`redact_names`) are exact: they are replaced wherever they occur, whatever the case, accents
#    (one letter or letter plus combining mark), compatibility form, apostrophe, hyphen, space, full stop or line break
#    between the parts, and invisible format characters inside them. See NamePattern.
# 2. Emails, phone numbers, amounts, postcodes, street lines and web addresses are a best-effort safety net: patterns
#    for the common forms. When a form is ambiguous the pattern leaves the text alone.
#
# Each pattern starts only at a token boundary (lookbehind), so runs of look-alike characters cannot make matching
# quadratic.
_LOCAL = r"[\w.%+~&=#/?^|\-]"
_EMAIL = re.compile(rf"(?<!{_LOCAL}){_LOCAL}+(?:['\u2019]{_LOCAL}+)*@[\w.\-]+\.[^\W\d_]{{2,}}")
_URL = re.compile(r"(?:[a-z][a-z0-9+.\-]*://|www\.)[^\s<>\"')\]]+", re.I)
# a bare domain (no scheme and no www.) is only taken when it is written entirely in lower case and ends in .com, .org,
# .net or a UK ending: "shop.example.com" yes, "Frobnic.NET", "logger.info", "ysmaray.me", "shop.example.io" and "logo.ai" no
_DOMAIN = re.compile(r"(?<![\w.\-])[a-z0-9\-]+(?:\.[a-z0-9\-]+)+(?:/[^\s<>\"')\]]*)?")
_TLDS = {"com", "org", "net", "co.uk", "org.uk", "ac.uk", "gov.uk"}
# Only these endings count: most short endings are also the last word of a code identifier (`logger.info`,
# `user.email`, `self.app`, `window.store`, `config.site`, `data.co`). A bare address that ends in one of those is left
# as written; the README gives the leak that costs.
# Money only when a currency marker is there: a symbol before or after the number, a currency word after it (pounds,
# quid, dollars, bucks, euros, gbp, usd, eur, pence, cents) or gbp, usd, eur before it, or one or two digits (or a decimal) and a p
# ("50p", "12.50p"). A bare number, a date, a decimal ("1.15"), "1080p" or a thousands-separated number ("1,500") is never
# redacted: those are often the rule. The number may use , . ' or a space (plain, no-break or thin) between groups, so
# "1.234,56", "1,234.56" and "12 500" are one amount, and a range ("£5-10", "£5k-£8k") is one amount.
_NUM = r"(?:\d{1,3}(?:[ \u00a0\u2009\u202f]\d{3})+(?:[.,]\d+)?|\d+(?:[.,\u202f\u00a0\u2009']\d+)*)"
_SUF = r"(?:[ \t]?(?:k|m|bn|million|thousand)\b)?"
_SYM = r"[£$€¥]"
_SP = r"[ \t\u00a0\u2009\u202f]{0,3}"
_RANGE = rf"(?:[ \t]?[\-\u2010-\u2015][ \t]?(?:{_SYM}{_SP})?(?:{_NUM}|\.\d+){_SUF})"
_MONEY = re.compile(
    rf"""
    (?:{_SYM}{_SP}(?:{_NUM}|\.\d+){_SUF}{_RANGE}?)
    | (?:(?<![\w.]){_NUM}{_SUF}{_RANGE}?{_SP}{_SYM}(?!\d))
    | (?:\b(?:gbp|usd|eur){_SP}{_NUM})
    | (?:(?<![\w.]){_NUM}{_RANGE}?{_SP}(?:k|m)?[ \t]?(?:quid|dollars|bucks|euros?|gbp|usd|eur|pence|cents)\b)
    """,
    re.I | re.X,
)
# "N pounds" is money only after a word about paying ("costs 40 pounds", "paid about 40 pounds") and never before "of"
# ("2 pounds of flour" is a weight); a bare "Np" (pence, or picas) and "$" with one digit ("$1" in a regex or a shell)
# are left alone.
_POUNDS = re.compile(
    rf"(?P<cue>\b(?:costs?|costing|prices?|priced|pay|pays|paid|paying|fees?|charge[sd]?|worth|budget|deposit|spend|spent"
    rf"|quoted?|invoiced?|refund(?:ed)?|salary|rent)(?:[ \t:]+[^\W\d_]\w{{0,11}}){{0,2}}[ \t:]+)"
    rf"(?P<amt>(?<![\w.]){_NUM}{_RANGE}?{_SP}(?:k|m)?[ \t]?pounds\b(?![ \t]+of\b))",
    re.I,
)
_LONE_DOLLAR = re.compile(r"^\$\s?\d$")


def _money_sub(m: re.Match[str]) -> str:
    return m.group(0) if _LONE_DOLLAR.match(m.group(0)) else "[amount]"


# UK postcodes written in capitals, with any white space between the halves, and only with a real UK area (or a Z area,
# which the reserved test postcodes use): "V8 4WD" and "A4 2PP" are not postcodes.
_POSTCODE = re.compile(r"(?<![\w])([A-Z]{1,2})\d[A-Z\d]?\s*\d[A-Z]{2}(?![\w])")
_AREAS = set(
    [
        "AB",
        "AL",
        "B",
        "BA",
        "BB",
        "BD",
        "BH",
        "BL",
        "BN",
        "BR",
        "BS",
        "BT",
        "CA",
        "CB",
        "CF",
        "CH",
        "CM",
        "CO",
        "CR",
        "CT",
        "CV",
        "CW",
        "DA",
        "DD",
        "DE",
        "DG",
        "DH",
        "DL",
        "DN",
        "DT",
        "DY",
        "E",
        "EC",
        "EH",
        "EN",
        "EX",
        "FK",
        "FY",
        "G",
        "GL",
        "GU",
        "GY",
        "HA",
        "HD",
        "HG",
        "HP",
        "HR",
        "HS",
        "HU",
        "HX",
        "IG",
        "IM",
        "IP",
        "IV",
        "JE",
        "KA",
        "KT",
        "KW",
        "KY",
        "L",
        "LA",
        "LD",
        "LE",
        "LL",
        "LN",
        "LS",
        "LU",
        "M",
        "ME",
        "MK",
        "ML",
        "N",
        "NE",
        "NG",
        "NN",
        "NP",
        "NR",
        "NW",
        "OL",
        "OX",
        "PA",
        "PE",
        "PH",
        "PL",
        "PO",
        "PR",
        "RG",
        "RH",
        "RM",
        "S",
        "SA",
        "SE",
        "SG",
        "SK",
        "SL",
        "SM",
        "SN",
        "SO",
        "SP",
        "SR",
        "SS",
        "ST",
        "SW",
        "SY",
        "TA",
        "TD",
        "TF",
        "TN",
        "TQ",
        "TR",
        "TS",
        "TW",
        "UB",
        "W",
        "WA",
        "WC",
        "WD",
        "WF",
        "WN",
        "WR",
        "WS",
        "WV",
        "YO",
        "ZE",
    ]
)
# A street line: a house number (a range, "14/2", "14 to 16"), one to four name words that start with a capital (St. too),
# and a street word that starts with a capital (or is all capitals): "14 Example Street", "9 Upper Old Mill Bank Lane",
# "3 St. Example Lane". Not after a word like Level, Floor or Room.
# Street words that are rarely anything else in "<number> <Name> <word>": the line is taken as an address on its own.
_STRONG_WORDS = ["Street", "St", "Road", "Rd", "Lane", "Ln", "Avenue", "Ave", "Crescent", "Boulevard"]
# Words that are also ordinary words in listings and tours ("3 Bed Terrace", "2 Day Drive", "3 Mile Walk", "5 Star
# Lodge"): the line is taken as an address only after a word such as "to" or "at" or "address:" ("Deliver to 9 Example
# Walk"), or when a UK postcode follows it.
_WEAK_WORDS = [
    "Gardens", "Close", "Court", "Ct", "Drive", "Dr", "Way", "Place", "Square", "Grove", "Hill", "Park",
    "Row", "Walk", "Mews", "Parade", "Rise", "Green", "Yard", "Lodge", "Terrace",
]  # fmt: skip
_STREET_WORDS = _STRONG_WORDS + _WEAK_WORDS
_STREET = "|".join(sorted({w for x in _STREET_WORDS for w in (x, x.upper())}, key=lambda w: (-len(w), w)))
_STRONG = {w for x in _STRONG_WORDS for w in (x, x.upper())}
# a number word before the street word ("3 Bed Terrace", "2 Day Road trip") means a count, not a house number
_COUNT_WORDS = {
    "bed", "beds", "bedroom", "bedrooms", "bath", "baths", "mile", "miles", "day", "days", "night", "nights", "hour",
    "hours", "minute", "minutes", "week", "weeks", "month", "months", "year", "years", "star", "stars", "foot", "feet",
    "acre", "acres", "inch", "metre", "meter", "wheel", "seater", "seat", "seats", "course", "piece", "point", "points",
    "step", "steps", "part", "person", "pack", "page", "pages", "hole", "holes", "storey", "story", "room", "rooms",
    "door", "man", "item", "items", "session", "lesson", "tier", "speed", "stop", "stage", "round", "lap", "laps",
}  # fmt: skip
_CUE_BEFORE = {"to", "at", "address", "from", "c/o", "deliver", "ship", "post", "send"}
_POSTCODE_AFTER = re.compile(r"[ \t]*,?[ \t]*(?:[A-Z][A-Z]?\d[A-Z\d]?[ \t]*\d[A-Z]{2}|\[postcode\])")
_WS = r"(?:[ \t\u00a0\u202f]+|[ \t]*\r?\n[ \t]*)"
_ADDRESS = re.compile(
    r"(?<![\w.])(?P<num>\d{1,4}[A-Za-z]?(?:(?:\s?[/\-\u2010-\u2015]\s?|\s(?:to|and|&)\s)\d{1,4}[A-Za-z]?)?),?"
    + _WS
    + r"(?P<name>(?:(?:St\.|[^\W\d_][\w'\u2019\-]*)"
    + _WS
    + r"){1,4}?)(?:"
    + r"(?P<street>"
    + _STREET
    + r"))\b"
)
_NOT_ADDRESS_BEFORE = {
    "level", "floor", "room", "gate", "bay", "platform", "terminal", "unit", "suite", "table", "chapter", "step",
    "section", "page", "slide", "item", "stage", "phase", "zone", "pier", "track", "lot", "seat", "row", "screen",
}  # fmt: skip
# A telephone number has a phone shape, not just digits: a UK number that starts 01, 02, 03, 05, 07, 08 or 09 (10 or 11
# digits, in any grouping, with spaces, dots, hyphens, dashes, slashes or brackets between them, also "0 7700 ..."), a
# number with a leading + (8 to 15 digits, also "+44 (0) 7700 ...") or 00 and a space or hyphen, or a bracketed or
# hyphenated 3-3-4 number. Digit runs without that shape (0004512, 0.1234567, 01 03 2026, 1 000 000 000,
# 10.0.40417.1234, 1234567890) are not phone numbers.
_PSEP = r"[ \t\u00a0\u202f.\-\u2010-\u2015/()]"
_PHONE = re.compile(
    r"(?<![\w.+])(?<!\d[ \-\u2010-\u2015/])(?:"
    r"\+\d[\d ().\-\u2010-\u2015/\u00a0\u202f]{6,22}\d"
    r"|00\d{1,3}[ \u00a0.\-\u2010-\u2015]\d[\d ().\-\u2010-\u2015/\u00a0]{6,18}\d"
    rf"|\(?0[ \-]?\d(?:{_PSEP}*\d){{8,9}}"
    r"|\(\d{3}\)[ \u00a0]?\d{3}[ \-\u2010-\u2015.]\d{4}"
    r"|\d{3}[\-\u2010-\u2015.]\d{3}[\-\u2010-\u2015.]\d{4}"
    r")(?![\w])"
)
_DATE_IN = re.compile(r"(?<!\d)\d{1,2}[./-]\d{1,2}[./-]\d{2,4}(?!\d)")


def _address_sub(m: re.Match[str]) -> str:
    before = m.string[: m.start()].split()
    if before and before[-1].strip(":,;()[]\"'").lower() in _NOT_ADDRESS_BEFORE:
        return m.group(0)
    words = m.group("name").split()
    if any(w.strip(".,").lower() in _COUNT_WORDS for w in words) or not all(w[0].isupper() for w in words):
        return m.group(0)
    if m.group("street") not in _STRONG:
        cue = bool(before) and before[-1].strip(":,;()[]\"'").lower() in _CUE_BEFORE
        if not cue and not _POSTCODE_AFTER.match(m.string, m.end()):
            return m.group(0)
    return "[address]"


_UNIT_ENDINGS = {
    "GB",
    "TB",
    "PB",
    "DB",
    "HZ",
}  # "S3 2GB": a bucket and a size, not a postcode (a real "N1 1GB" is missed)


def _postcode_sub(m: re.Match[str]) -> str:
    area = m.group(1)
    whole = m.group(0)
    squeezed = "".join(whole.split())
    if squeezed[-2:] in _UNIT_ENDINGS and len(squeezed) <= 5:
        return whole
    return "[postcode]" if area in _AREAS or area.startswith("Z") else whole


def _domain_sub(m: re.Match[str]) -> str:
    host = m.group(0).split("/", 1)[0].lower().rstrip(".")
    labels = host.split(".")
    if labels[-1] in _TLDS or ".".join(labels[-2:]) in _TLDS:
        return "[url]"
    return m.group(0)


def _isbn10(s: str) -> bool:
    """Four hyphen groups of ten digits with a valid ISBN-10 check digit: a book, not a telephone."""
    groups = s.split("-")
    digits = "".join(groups)
    if (
        len(groups) != 4
        or len(digits) != 10
        or not digits[:9].isdigit()
        or not (digits[9].isdigit() or digits[9] in "xX")
    ):
        return False
    total = sum((10 - i) * int(c) for i, c in enumerate(digits[:9])) + (10 if digits[9] in "xX" else int(digits[9]))
    return total % 11 == 0


_ISBN_BEFORE = re.compile(r"isbn(?:-?10)?[ \t:]*$", re.I)


def _phone_sub(m: re.Match[str]) -> str:
    s = m.group(0).strip()
    if _ISBN_BEFORE.search(m.string[max(0, m.start() - 12) : m.start()]) or _isbn10(s):
        return m.group(0)
    digits = re.sub(r"\D", "", s)
    if s.startswith("+"):
        ok = 8 <= len(digits) <= 15
    elif s.startswith("00") and len(digits) >= 12:
        ok = len(digits) <= 17
    elif s.lstrip("(").startswith("0"):
        groups = [g for g in re.split(r"\D+", s) if g]
        ok = 10 <= len(digits) <= 11 and digits[1] in "1235789" and not _DATE_IN.search(s)
        ok = ok and (len(digits) == 11 or len(groups) != 2)
    else:
        ok = len(digits) == 10
    return "[phone]" if ok else m.group(0)


# between the parts of a listed name: white space (also a line break), apostrophes of every kind, hyphens and dashes,
# minus, soft hyphen, underscore, full stop, slash, backslash, plus and middle dot
_SEPCHARS = r"\s'\u2018\u2019\u02bc`\u00b4\-\u2010-\u2015\u2212\u00ad_./\\+\u00b7\x00"
_SEP = re.compile(rf"[{_SEPCHARS}]+")


def fold_char(c: str) -> str:
    """`c` as lower-case plain letters, possibly more than one: "É" -> "e", "ß" -> "ss", "Þ" -> "th"."""
    return ascii_letters(c).lower() if not c.isascii() else c.lower()


CAMEL_OPT = "\x00?"
CAMEL = "\x00"  # a mark placed between a lower-case letter and a capital that follows it ("sendQuorrinaVelsthwaite")


def _fold_marks(s: str, camel: bool = False) -> tuple[str, list[int], list[int]]:
    """`s` folded letter by letter (accents, case, compatibility forms, letters such as ß and æ as two
    letters), with a combining mark or an invisible format character joined to the letter before it, so a name typed as
    "e" plus an accent matches like the single accented letter. Returns the folded text and, for each of its
    characters, where it starts and ends in `s`. With `camel`, a mark is put (as an empty piece of `s`) between a
    lower-case letter and a capital after it, so a name glued to a word in camel case has an edge."""
    out: list[str] = []
    starts: list[int] = []
    ends: list[int] = []
    prev = ""
    for i, c in enumerate(s):
        if ends and (unicodedata.combining(c) or unicodedata.category(c) == "Cf"):
            ends[-1] = i + 1
            continue
        if camel and prev.islower() and c.isupper():
            out.append(CAMEL)
            starts.append(i)
            ends.append(i)
        prev = c
        for f in fold_char(c):
            out.append(f)
            starts.append(i)
            ends.append(i + 1)
    return "".join(out), starts, ends


def fold_text(s: str) -> str:
    return _fold_marks(s)[0]


class NamePattern:
    """The names you listed: exact. A name matches whatever the case, with accents folded ("Léontine" is also
    "Leontine", typed as one letter or as a letter and a combining accent), ß/æ/þ and the like as their
    plain letters, and any run of white space (a line break too), apostrophe (' ’ ʼ and the like), hyphen,
    dash, underscore or full stop between the parts of a name, or none ("Anne-Marie", "Anne Marie", "Annemarie",
    "Wendeline J. Quabbenhurst" and "Wendeline J Quabbenhurst"). A name matches wherever it is not next to a letter:
    `_`, digits, `/`, `.`, `@` and the like end it ("invoice_quorrina_velsthwaite.pdf", "@QuorrinaVelsthwaite2"), and
    so does a change from a lower-case letter to a capital ("sendQuorrinaVelsthwaite", "QuorrinaVelsthwaiteInvoice").
    Letters on either side with no such change keep a different word apart ("Annabelle" is not "Anna").
    `sub` replaces a match in the original text."""

    def __init__(self, names: list[str]) -> None:
        parts = []
        for n in names:
            tokens = [t for t in _SEP.split(fold_text(n)) if t]
            if tokens:
                # a camel-case mark may sit anywhere inside a token ("lÉontine" typed with a capital in the middle)
                parts.append(rf"[{_SEPCHARS}]*".join(CAMEL_OPT.join(re.escape(c) for c in t) for t in tokens))
        self._rx = re.compile(r"(?<![^\W\d_])(?:" + "|".join(parts) + r")(?![^\W\d_])")

    def sub(self, repl: str, text: str) -> str:
        folded, starts, ends = _fold_marks(text, camel=True)
        out: list[str] = []
        pos = 0
        for m in self._rx.finditer(folded):
            out += [text[pos : starts[m.start()]], repl]
            pos = ends[m.end() - 1]
        out.append(text[pos:])
        return "".join(out)


def compile_names(names: Iterable[str]) -> NamePattern | None:
    cleaned = sorted({n.strip() for n in names if n and n.strip()}, key=lambda n: (-len(n), n))
    return NamePattern(cleaned) if cleaned else None


def compile_name_parts(names: Iterable[str]) -> NamePattern | None:
    """The listed names and each word of them (three letters or more), for the places where a part of a name is as
    telling as the whole: a scope name becomes a heading, a folder and a zip name ("Quorrina" for "Quorrina Velsthwaite")."""
    parts: set[str] = set()
    for n in names:
        if n and n.strip():
            parts.add(n.strip())
            parts |= {t for t in _SEP.split(n) if sum(c.isalpha() for c in t) >= 3}
    return compile_names(parts)


def redact(text: str, names: Iterable[str] | NamePattern | None = None) -> str:
    """Replace the listed names (exact), then emails, web addresses, street lines, UK postcodes, amounts with a
    currency marker and phone numbers (a best-effort net), then the names once more."""
    if len(text) > MAX_REDACT_CHARS:
        cut = MAX_REDACT_CHARS
        while cut < len(text) and cut < MAX_REDACT_CHARS + 500 and not text[cut - 1].isspace():
            cut += 1  # never cut inside an email address, a number or a name
        text = text[:cut] + " ..."
    pattern = names if isinstance(names, NamePattern) else compile_names(names or [])
    out = _EMAIL.sub("[email]", text)
    out = _URL.sub("[url]", out)
    out = _DOMAIN.sub(_domain_sub, out)
    if pattern is not None:
        out = pattern.sub("[name]", out)  # the exact part goes first, so no pattern can cut a name in two
    out = _POSTCODE.sub(_postcode_sub, out)
    out = _ADDRESS.sub(_address_sub, out)
    out = _MONEY.sub(_money_sub, out)
    out = _POUNDS.sub(lambda m: m.group("cue") + "[amount]", out)
    out = _PHONE.sub(_phone_sub, out)
    if pattern is not None:
        out = pattern.sub("[name]", out)
    return out


_PLACEHOLDER_START = re.compile(r"\[(?:email|phone|url|name|amount|address|postcode)\]")


def redact_cut(text: str, limit: int, names: Iterable[str] | NamePattern | None = None) -> str:
    """Redact `text` whole, then cut the result to `limit` characters (with "..."), never inside a placeholder such as
    `[email]`. Redacting first means a cut can never leave half an email address or half a listed name behind."""
    out = " ".join(redact(text, names).split())
    if not limit or len(out) <= limit:
        return out
    cut = limit
    for m in _PLACEHOLDER_START.finditer(out):
        if m.start() < cut < m.end():
            cut = m.start()
            break
    return out[:cut].rstrip() + "..."
