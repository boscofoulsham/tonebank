"""PII redaction applied to everything tonebank writes (rules, titles, examples)."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable

from .textfold import ascii_letters

MAX_REDACT_CHARS = 10_000  # callers pass sentences, titles and short snippets; longer input is cut, not scanned

# Each pattern starts only at a token boundary (lookbehind), so runs of look-alike characters cannot
# make matching quadratic.
_EMAIL = re.compile(r"(?<![\w.%+~\-])[\w.%+~\-]+(?:['\u2019][\w.%+~\-]+)*@[\w.\-]+\.[^\W\d_]{2,}")
_URL = re.compile(r"(?:https?://|www\.)[^\s<>\"')\]]+", re.I)
# a bare domain (no https:// and no www.) is only taken when it is written entirely in lower case: "shop.example.com"
# yes, "Frobnic.NET" and "Wibblet.io" no
_DOMAIN = re.compile(r"(?<![\w.\-])[a-z0-9\-]+(?:\.[a-z0-9\-]+)+(?:/[^\s<>\"')\]]*)?")
_TLDS = {
    # generic and common
    "com",
    "org",
    "net",
    "io",
    "co",
    "app",
    "dev",
    "ai",
    "shop",
    "store",
    "online",
    "site",
    "info",
    "biz",
    "xyz",
    "tech",
    "tv",
    "cc",
    "example",
    "bakery",
    "london",
    "email",
    "uk",
    "co.uk",
    "org.uk",
    # country codes people write business addresses with
    "ie",
    "de",
    "fr",
    "es",
    "nl",
    "ch",
    "se",
    "dk",
    "fi",
    "pl",
    "pt",
    "eu",
    "ca",
    "au",
    "nz",
    "jp",
    "cn",
    "br",
    "mx",
    "za",
    "ae",
    "sg",
    "hk",
    "ru",
    "gr",
    "cz",
    "ro",
    "hu",
}
# Money only when a currency marker is there: a symbol before or after the number, or a currency word after it (pounds,
# quid, dollars, euros, gbp, p, pence, cents). A bare number, a date, a decimal ("1.15") or a thousands-separated number
# ("1,500") is never redacted: those are often the rule. The number may use , . or a thin or no-break space between
# groups, so "1.234,56" and "1,234.56" are one amount.
_NUM = r"\d+(?:[.,\u202f\u00a0']\d+)*"
_MONEY = re.compile(
    rf"""
    (?:[£$€¥][ \t\u00a0]?{_NUM}(?:[ \t]?(?:k|m|bn|million|thousand)\b)?)
    | (?:(?<![\w.]){_NUM}[ \t\u00a0]?[£$€¥](?!\d))
    | (?:\b(?:gbp|usd|eur)[ \t\u00a0]?{_NUM})
    | (?:(?<![\w.]){_NUM}[ \t\u00a0]?(?:k|m)?[ \t]?(?:pounds|quid|dollars|bucks|euros?|gbp|usd|eur|pence|cents)\b)
    | (?:(?<![\w.]){_NUM}p(?!\.?m\b)\b)
    """,
    re.I | re.X,
)
# UK postcodes, and street lines: a house number, one to three name words and a street word. The common-word street
# endings (Close, Court, Hill, Park, Way ...) count only when capitalised, so "3 short paragraphs close" is left alone.
_POSTCODE = re.compile(r"(?<![\w])[A-Z]{1,2}\d[A-Z\d]?\s*\d[A-Z]{2}(?![\w])")
# a street line: a house number (or a range), one to four name words that start with a capital, and a street word that
# starts with a capital (or is all capitals): "14 Example Street", "9 Upper Old Mill Bank Lane", "14 Élise Road"
_STREET_WORDS = [
    "Street",
    "St",
    "Road",
    "Rd",
    "Lane",
    "Ln",
    "Avenue",
    "Ave",
    "Crescent",
    "Terrace",
    "Gardens",
    "Boulevard",
    "Close",
    "Court",
    "Ct",
    "Drive",
    "Dr",
    "Way",
    "Place",
    "Square",
    "Grove",
    "Hill",
    "Park",
    "Row",
    "Walk",
    "Mews",
    "Parade",
    "Rise",
    "Green",
    "Yard",
    "Lodge",
]
_STREET = "|".join(sorted({w for x in _STREET_WORDS for w in (x, x.upper())}, key=lambda w: (-len(w), w)))
_ADDRESS = re.compile(
    r"(?<![\w.])\d{1,4}[A-Za-z]?(?:\s?[-\u2010-\u2015]\s?\d{1,4}[A-Za-z]?)?,?[ \t]+"
    r"(?:[^\W\d_][\w'\u2019\-]*[ \t]+){1,4}?(?:" + _STREET + r")\b"
)
# A telephone number has a phone shape, not just digits: a UK number with its leading 0 (10 or 11 digits, in groups, with
# spaces, dots, hyphens, dashes or a slash between them, area code optionally in brackets), a number with a leading +
# (8 to 15 digits, also "+44 (0) 7700 ..."), or a bracketed or hyphenated 3-3-4 number. Digit runs without that shape
# (0004512, 0.1234567, 01 03 2026, 1 000 000 000, 10.0.40417.1234) are not phone numbers.
_PSEP = r"[ \t\u00a0.\-\u2010-\u2015/]"
_PHONE = re.compile(
    r"(?<![\w.+])(?:"
    r"\+\d[\d ().\-\u2010-\u2015/\u00a0]{6,22}\d"
    r"|00\d{1,3}[ \u00a0.\-\u2010-\u2015]\d[\d ().\-\u2010-\u2015/\u00a0]{6,18}\d"
    rf"|\(?0\d{{2,4}}\)?{_PSEP}?\d{{3,4}}{_PSEP}?\d{{3,4}}"
    r"|\(\d{3}\)[ \u00a0]?\d{3}[ \-\u2010-\u2015.]\d{4}"
    r"|\d{3}[\-\u2010-\u2015.]\d{3}[\-\u2010-\u2015.]\d{4}"
    r")(?![\w])"
)
_DATE_LIKE = re.compile(r"^\d{4}[-/.]\d{1,2}[-/.]\d{1,2}$|^\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}$")


def _address_sub(m: re.Match[str]) -> str:
    words = [t for t in m.group(0).split() if not t[0].isdigit() and t.strip("-\u2010\u2011\u2012\u2013\u2014\u2015")]
    if all(w[0].isupper() for w in words[:-1]):
        return "[address]"
    return m.group(0)


def _domain_sub(m: re.Match[str]) -> str:
    host = m.group(0).split("/", 1)[0].lower().rstrip(".")
    labels = host.split(".")
    if labels[-1] in _TLDS or ".".join(labels[-2:]) in _TLDS:
        return "[url]"
    return m.group(0)


def _phone_sub(m: re.Match[str]) -> str:
    s = m.group(0).strip()
    digits = re.sub(r"\D", "", s)
    if _DATE_LIKE.match(s):
        return m.group(0)
    if s.startswith("+"):
        ok = 8 <= len(digits) <= 15
    elif s.startswith("00") and len(digits) >= 12:
        ok = len(digits) <= 17
    elif s.lstrip("(").startswith("0"):
        ok = 10 <= len(digits) <= 11
    else:
        ok = len(digits) == 10
    return "[phone]" if ok else m.group(0)


_SEP = re.compile(r"[\s'\u2019\-\u2010-\u2015]+")


def fold_char(c: str) -> str:
    """One character as lower-case plain letters, always one character: "\u00c9" -> "e", "\u00df" stays."""
    f = ascii_letters(c).lower() if not c.isascii() else c.lower()
    return f if len(f) == 1 else c


def _fold_marks(s: str) -> tuple[str, list[int], list[int]]:
    """`s` folded one letter at a time (accents, case, compatibility forms), with a combining mark joined to the letter
    before it, so a name typed as "e" plus an accent matches the same as the single accented letter. Returns the folded
    text and, for each of its characters, where it starts and ends in `s`."""
    out: list[str] = []
    starts: list[int] = []
    ends: list[int] = []
    for i, c in enumerate(s):
        if out and unicodedata.combining(c):
            ends[-1] = i + 1
            continue
        out.append(fold_char(c))
        starts.append(i)
        ends.append(i + 1)
    return "".join(out), starts, ends


def fold_text(s: str) -> str:
    return _fold_marks(s)[0]


class NamePattern:
    """The names you listed, matched whatever the case, with accents folded ("L\u00e9ontine" is also "Leontine", whether
    typed as one letter or as a letter and a combining accent) and a space, hyphen or apostrophe between the parts of a
    name interchangeable or missing ("Anne-Marie", "Anne Marie", "Annemarie"). `sub` replaces a match in the original
    text."""

    def __init__(self, names: list[str]) -> None:
        parts = []
        for n in names:
            tokens = [t for t in _SEP.split(fold_text(n)) if t]
            if tokens:
                parts.append(r"[\s'\u2019\-\u2010-\u2015]*".join(re.escape(t) for t in tokens))
        self._rx = re.compile(r"(?<!\w)(?:" + "|".join(parts) + r")(?!\w)")

    def sub(self, repl: str, text: str) -> str:
        folded, starts, ends = _fold_marks(text)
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


def redact(text: str, names: Iterable[str] | NamePattern | None = None) -> str:
    """Replace emails, URLs, street addresses, UK postcodes, phone numbers, money with a currency marker, and listed names."""
    if len(text) > MAX_REDACT_CHARS:
        cut = MAX_REDACT_CHARS
        while cut < len(text) and cut < MAX_REDACT_CHARS + 500 and not text[cut - 1].isspace():
            cut += 1  # never cut inside an email address, a number or a name
        text = text[:cut] + " ..."
    out = _URL.sub("[url]", text)
    out = _EMAIL.sub("[email]", out)
    out = _DOMAIN.sub(_domain_sub, out)
    out = _ADDRESS.sub(_address_sub, out)
    out = _POSTCODE.sub("[postcode]", out)
    out = _MONEY.sub("[amount]", out)
    out = _PHONE.sub(_phone_sub, out)
    pattern = names if isinstance(names, NamePattern) else compile_names(names or [])
    if pattern is not None:
        out = pattern.sub("[name]", out)
    return out


_PLACEHOLDER_START = re.compile(r"\[(?:email|phone|url|name|amount|address|postcode)\]")


def redact_cut(text: str, limit: int, names: Iterable[str] | NamePattern | None = None) -> str:
    """Redact `text` whole, then cut the result to `limit` characters (with "..."), never inside a placeholder such as
    `[email]`. Redacting first means a cut can never leave half an email address or half a listed name behind."""
    out = redact(" ".join(text.split()), names)
    if not limit or len(out) <= limit:
        return out
    cut = limit
    for m in _PLACEHOLDER_START.finditer(out):
        if m.start() < cut < m.end():
            cut = m.start()
            break
    return out[:cut].rstrip() + "..."
