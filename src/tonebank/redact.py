"""PII redaction applied to everything tonebank writes (rules, titles, examples)."""

from __future__ import annotations

import re
from collections.abc import Iterable

from .textfold import ascii_letters

MAX_REDACT_CHARS = 10_000  # callers pass sentences, titles and short snippets; longer input is cut, not scanned

# Each pattern starts only at a token boundary (lookbehind), so runs of look-alike characters cannot
# make matching quadratic.
_EMAIL = re.compile(r"(?<![\w.%+\-])[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")
_URL = re.compile(r"(?:https?://|www\.)[^\s<>\"')\]]+", re.I)
_DOMAIN = re.compile(r"(?<![\w.\-])[a-z0-9\-]+(?:\.[a-z0-9\-]+)+(?:/[^\s<>\"')\]]*)?", re.I)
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
# Money only when a currency marker is there: a symbol before the number, or a currency word after it. A bare number,
# a date, a decimal ("1.15") or a thousands-separated number ("1,500") is never redacted: those are often the rule.
_MONEY = re.compile(
    r"""
    (?:[£$€¥]\s?\d[\d,]*(?:\.\d+)?(?:\s?(?:k|m|bn|million|thousand)\b)?)
    | (?:\b(?:gbp|usd|eur)\s?\d[\d,]*(?:\.\d+)?)
    | (?:\b\d[\d,]*(?:\.\d+)?\s?(?:k|m)?\s?(?:pounds|quid|dollars|bucks|euros?|gbp|usd|eur)\b)
    """,
    re.I | re.X,
)
# UK postcodes, and street lines: a house number, one to three name words and a street word. The common-word street
# endings (Close, Court, Hill, Park, Way ...) count only when capitalised, so "3 short paragraphs close" is left alone.
_POSTCODE = re.compile(r"(?<![\w])[A-Z]{1,2}\d[A-Z\d]?\s?\d[A-Z]{2}(?![\w])")
_STREET_SURE = r"(?:street|st|road|rd|lane|ln|avenue|ave|crescent|terrace|gardens|boulevard)"
_STREET_COMMON = (
    r"(?:Close|Court|Ct|Drive|Dr|Way|Place|Square|Grove|Hill|Park|Row|Walk|Mews|Parade|Rise|Green|Yard|Lodge)"
)
_ADDRESS = re.compile(
    r"(?<![\w.])\d{1,4}[A-Za-z]?(?:-\d{1,4})?,?\s+(?:[A-Za-z][\w'\u2019-]*\s+){1,3}(?:"
    + _STREET_SURE
    + r"\b|(?-i:"
    + _STREET_COMMON
    + r")\b)",
    re.I,
)
_PHONE = re.compile(r"(?<![\w.])\+?\(?\d[\d\s().\-]{5,}\d(?![\w])")
_DATE_LIKE = re.compile(r"^\d{4}[-/.]\d{1,2}[-/.]\d{1,2}$|^\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}$")


def _domain_sub(m: re.Match[str]) -> str:
    host = m.group(0).split("/", 1)[0].lower().rstrip(".")
    labels = host.split(".")
    if labels[-1] in _TLDS or ".".join(labels[-2:]) in _TLDS:
        return "[url]"
    return m.group(0)


def _phone_sub(m: re.Match[str]) -> str:
    s = m.group(0).strip()
    digits = re.sub(r"\D", "", s)
    if not 7 <= len(digits) <= 15 or _DATE_LIKE.match(s):
        return m.group(0)
    if not (s[0] in "+(0" or len(digits) >= 10):  # "10 20 30 40" is a list of numbers, not a telephone number
        return m.group(0)
    return "[phone]"


_SEP = re.compile(r"[\s'\u2019\-\u2010-\u2015]+")


def fold_char(c: str) -> str:
    """One character as lower-case plain letters, always one character: "\u00c9" -> "e", "\u00df" stays."""
    f = ascii_letters(c).lower() if not c.isascii() else c.lower()
    return f if len(f) == 1 else c


def fold_text(s: str) -> str:
    return "".join(fold_char(c) for c in s)


class NamePattern:
    """The names you listed, matched whatever the case, with accents folded ("L\u00e9ontine" is also "Leontine") and
    a space, hyphen or apostrophe between the parts of a name interchangeable or missing ("Anne-Marie", "Anne Marie",
    "Annemarie"). `sub` replaces a match in the original text."""

    def __init__(self, names: list[str]) -> None:
        parts = []
        for n in names:
            tokens = [t for t in _SEP.split(fold_text(n)) if t]
            if tokens:
                parts.append(r"[\s'\u2019\-\u2010-\u2015]*".join(re.escape(t) for t in tokens))
        self._rx = re.compile(r"(?<!\w)(?:" + "|".join(parts) + r")(?!\w)")

    def sub(self, repl: str, text: str) -> str:
        folded = fold_text(text)
        out: list[str] = []
        pos = 0
        for m in self._rx.finditer(folded):
            out += [text[pos : m.start()], repl]
            pos = m.end()
        out.append(text[pos:])
        return "".join(out)


def compile_names(names: Iterable[str]) -> NamePattern | None:
    cleaned = sorted({n.strip() for n in names if n and n.strip()}, key=lambda n: (-len(n), n))
    return NamePattern(cleaned) if cleaned else None


def redact(text: str, names: Iterable[str] | NamePattern | None = None) -> str:
    """Replace emails, URLs, street addresses, UK postcodes, phone numbers, money with a currency marker, and listed names."""
    if len(text) > MAX_REDACT_CHARS:
        text = text[:MAX_REDACT_CHARS] + " ..."
    out = _URL.sub("[url]", text)
    out = _EMAIL.sub("[email]", out)
    out = _DOMAIN.sub(_domain_sub, out)
    out = _ADDRESS.sub("[address]", out)
    out = _POSTCODE.sub("[postcode]", out)
    out = _MONEY.sub("[amount]", out)
    out = _PHONE.sub(_phone_sub, out)
    pattern = names if isinstance(names, NamePattern) else compile_names(names or [])
    if pattern is not None:
        out = pattern.sub("[name]", out)
    return out
