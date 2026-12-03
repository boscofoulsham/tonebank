"""PII redaction applied to everything tonebank writes (rules, titles, examples)."""

from __future__ import annotations

import re
from collections.abc import Iterable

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
_MONEY = re.compile(
    r"""
    (?:[£$€¥]\s?\d[\d,]*(?:\.\d+)?(?:\s?(?:k|m|bn|million|thousand)\b)?)
    | (?:\b(?:gbp|usd|eur)\s?\d[\d,]*(?:\.\d+)?)
    | (?:\b\d[\d,]*(?:\.\d+)?\s?(?:k|m)?\s?(?:pounds|quid|dollars|bucks|euros?|gbp|usd|eur)\b)
    | (?:\b\d{1,3}(?:,\d{3})+(?:\.\d{2})?\b)
    | (?:(?<![\w.])\d+\.\d{2}\b)
    """,
    re.I | re.X,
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
    return "[phone]"


def compile_names(names: Iterable[str]) -> re.Pattern[str] | None:
    cleaned = sorted({n.strip() for n in names if n and n.strip()}, key=lambda n: (-len(n), n))
    if not cleaned:
        return None
    return re.compile(r"(?<!\w)(?:" + "|".join(re.escape(n) for n in cleaned) + r")(?!\w)", re.I)


def redact(text: str, names: Iterable[str] | re.Pattern[str] | None = None) -> str:
    """Replace emails, URLs, phone numbers, money-like numbers and listed names."""
    if len(text) > MAX_REDACT_CHARS:
        text = text[:MAX_REDACT_CHARS] + " ..."
    out = _URL.sub("[url]", text)
    out = _EMAIL.sub("[email]", out)
    out = _DOMAIN.sub(_domain_sub, out)
    out = _MONEY.sub("[amount]", out)
    out = _PHONE.sub(_phone_sub, out)
    pattern = names if isinstance(names, re.Pattern) else compile_names(names or [])
    if pattern is not None:
        out = pattern.sub("[name]", out)
    return out
