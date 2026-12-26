"""PII redaction applied to everything tonebank writes (rules, titles, examples)."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Callable, Iterable

from .textfold import ascii_letters

MAX_REDACT_CHARS = 10_000  # callers pass sentences, titles and short snippets; longer input is cut, not scanned

# Redaction has two parts with different promises.
#
# 1. The names you list (`redact_names`) are exact: they are replaced wherever they occur, whatever the case, accents
#    (one letter or letter plus combining mark), compatibility form, apostrophe, hyphen, space, full stop or line break
#    between the parts, and invisible format characters inside them, and with or without a middle name or initial. See
#    NamePattern. They are found first, and stand as one marker character while the other patterns run.
# 2. Emails, phone numbers, amounts, postcodes, street lines and web addresses are a best-effort safety net: patterns
#    for the common forms, precision first. When a form is ambiguous the pattern leaves the text alone.
#
# Each pattern starts only at a token boundary (lookbehind), so runs of look-alike characters cannot make matching
# quadratic.
_GLUED = "\ufdd0"  # a listed name written without white space ("ysolde.marrowkin"): it can be a part of an address
_SPACED = "\ufdd1"  # a listed name written with white space: it stands before or beside an address, not in it
_MARKS = _GLUED + _SPACED  # Unicode noncharacters, reserved for use inside a program
_LOCAL = rf"[\w.%+~&=#/?^|\-{_MARKS}]"
# not a version ("pkg@1.2.0-beta.next"), an image size ("icon@2x.png") or a call (an @ and a dot before a bracket)
_EMAIL = re.compile(
    rf"(?<!{_LOCAL}){_LOCAL}+(?:['\u2019]{_LOCAL}+)*@(?!v?\d+\.\d|\d+x\.)[\w.\-{_MARKS}]+\.[^\W\d_]{{2,}}(?!\()"
)
# a scheme or www. and a host that is not the local machine or a template slot ("https://{host}/", "http://$HOST")
_URL = re.compile(
    r"(?:[a-z][a-z0-9+.\-]*://|www\.)(?!localhost\b|127\.0\.0\.1\b|0\.0\.0\.0\b)" + rf"[\w\[{_MARKS}][^\s<>\"')\]]*",
    re.I,
)
# A bare domain (no scheme and no www.) is only taken when it is written entirely in lower case, no code sign stands
# next to it ("settings.com_port", "$row.com", "x.com()", "x.com = 3") and it ends in .com or a UK ending; .org and .net
# only after a word such as "visit" or "website", because `team.org` and `invoice.net` are also code names. All other
# endings are left as written: most are also the last word of a code name (`logger.info`, `user.email`, `data.co`).
_DOMAIN = re.compile(
    rf"(?<![\w.\-$@{{{_MARKS}])[a-z0-9\-{_MARKS}]+(?:\.[a-z0-9\-{_MARKS}]+)+(?!\w|\.\w|[(\[{_MARKS}]|[ \t]*=)"
    r"(?:/[^\s<>\"')\]]*)?"
)
_TLDS = {"com", "co.uk", "org.uk", "ac.uk", "gov.uk"}
_CUED_TLDS = {"org", "net"}
_SITE_BEFORE = re.compile(
    r"\b(?:visit|website|web|site|url|homepage|domain|(?:online|book|shop|order|buy|us) at)[ \t:]*(?:is|at)?[ \t:(<\"']*$",
    re.I,
)
_CODE_OBJECTS = {
    "self", "this", "cls", "obj", "app", "cfg", "config", "conf", "settings", "options", "opts", "params", "props", "args",
    "env", "ctx", "context", "request", "req", "response", "res", "payload", "data", "row", "item", "record", "event",
    "window", "document", "process", "serial", "ports", "df",
}  # fmt: skip
# Money only when a currency marker is there: a symbol before or after the number, a currency word after it (pounds,
# quid, dollars, bucks, euros, gbp, usd, eur, pence, cents) or gbp, usd, eur before it, or one or two digits (or a decimal) and a p
# ("50p", "12.50p"). A bare number, a date, a decimal ("1.15"), "1080p" or a thousands-separated number ("1,500") is never
# redacted: those are often the rule. The number may use , . ' or a space (plain, no-break or thin) between groups, so
# "1.234,56", "1,234.56" and "12 500" are one amount, and a range ("£5-10", "£5k-£8k") is one amount.
_NUM = r"(?:\d{1,3}(?:[ \u00a0\u2009\u202f]\d{3})+(?:[.,]\d+)?|\d+(?:[.,\u202f\u00a0\u2009']\d+)*)"
_SUF = r"(?:[ \t]?(?:k|m|bn|million|thousand)\b)?"
_SYM = r"[£$€¥]"
_SP = r"[ \t\u00a0\u2009\u202f]{0,3}"
# the second half of a range needs its own symbol when there are spaces round the dash ("£20 - 10 cards" is no range)
_RANGE = rf"(?:(?:[\-\u2010-\u2015]|[ \t]?[\-\u2010-\u2015][ \t]?(?={_SYM}))(?:{_SYM}{_SP})?(?:{_NUM}|\.\d+){_SUF})"
_MONEY = re.compile(
    rf"""
    (?:(?:[£€¥]|(?:(?<![\w$])|(?<=\bUS))\$){_SP}(?:{_NUM}|\.\d+){_SUF}{_RANGE}?)
    | (?:(?<![\w.]){_NUM}{_SUF}{_RANGE}?{_SP}[£€¥](?!\d))
    | (?:\b(?:gbp|usd|eur){_SP}{_NUM}{_SUF}(?!\w))
    | (?:(?<![\w.]){_NUM}{_RANGE}?{_SP}(?:k|m)?[ \t]?(?:quid|dollars|bucks|euros?|gbp|usd|eur|pence|cents)\b)
    """,
    re.I | re.X,
)
# "N pounds" is money only after a word about paying ("costs 40 pounds", "paid about 40 pounds") and never before "of"
# ("2 pounds of flour" is a weight); a bare "Np" (pence, or picas) is left alone.
_PAY = (
    r"\b(?:costs?|costing|prices?|priced|pay|pays|paid|paying|fees?|charge[sd]?|worth|budget|deposit|spend|spent"
    r"|quoted?|invoiced?|refund(?:ed)?|salary|rent)"
)
_PAY_GAP = r"(?:[ \t:]+(?!(?:per|every|as|with|by|in|each)\b)[^\W\d_]\w{0,11}){0,2}[ \t:]+"
_POUNDS = re.compile(
    rf"(?P<cue>{_PAY}{_PAY_GAP})(?P<amt>(?<![\w.]){_NUM}{_RANGE}?{_SP}(?:k|m)?[ \t]?pounds\b(?![ \t]+of\b))",
    re.I,
)
_PAY_BEFORE = re.compile(_PAY + _PAY_GAP + "$", re.I)
# "$" and one digit is a regex or shell group, and "$" and two digits is an awk field or a query parameter as often as a
# price: the first is always left alone, the second (also "$10-$20") unless a word about paying stands before it.
_FIELD = re.compile(r"^\$\s*\d{1,2}(?:\s?[\-\u2010-\u2015]\s?\$?\s*\d{1,2})?$")
_ONE_DIGIT = re.compile(r"^\$\s*\d$")
_YEAR_EURO = re.compile(r"^(?:19|20)\d\d\s+euro$", re.I)  # "the 2024 Euro final"
_OPINION = re.compile(r"\b(?:my|your|his|her|our|their)\s+$", re.I)  # "just my 2 cents"


def _money_sub(m: re.Match[str]) -> str:
    s = m.group(0)
    before = m.string[max(0, m.start() - 60) : m.start()]
    if _ONE_DIGIT.match(s) or _YEAR_EURO.match(s) or (s.lower() == "2 cents" and _OPINION.search(before)):
        return s
    if _FIELD.match(s) and not _PAY_BEFORE.search(before):
        return s
    return "[amount]"


# UK postcodes written in capitals, with white space between the halves (without any only after the word "postcode": else
# "ZZ14AB" is as likely a product code), and only with a real UK area (or a Z area, which the reserved test postcodes
# use): "V8 4WD" and "A4 2PP" are not postcodes. The last two letters are never C, I, K, M, O or V in a real one, so
# "Z8 5MM" and "Z10 5KG" are not either.
_POSTCODE = re.compile(r"(?<![\w])([A-Z]{1,2})\d[A-Z\d]?(\s*)(\d)([ABD-HJLNP-UW-Z]{2})(?![\w])")
_POSTCODE_WORD = re.compile(r"\bpost ?code(?: is)?[ \t:]*$", re.I)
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
# "3 St. Example Lane". The same shape is a headline or a product in "10 Reasons To Hit The Road", "3 Mile Walk" and
# "the 3 Carbon Road", so it is taken only after a word such as "to", "at" or "address:", or before a UK postcode.
_STREET_WORDS = [
    "Street", "St", "Road", "Rd", "Lane", "Ln", "Avenue", "Ave", "Crescent", "Boulevard",
    "Gardens", "Close", "Court", "Ct", "Drive", "Dr", "Way", "Place", "Square", "Grove", "Hill", "Park",
    "Row", "Walk", "Mews", "Parade", "Rise", "Green", "Yard", "Lodge", "Terrace",
]  # fmt: skip
_STREET = "|".join(sorted({w for x in _STREET_WORDS for w in (x, x.upper())}, key=lambda w: (-len(w), w)))
# a number word before the street word ("3 Bed Terrace", "2 Day Road trip") means a count, not a house number
_COUNT_WORDS = {
    "bed", "beds", "bedroom", "bedrooms", "bath", "baths", "mile", "miles", "day", "days", "night", "nights", "hour",
    "hours", "minute", "minutes", "week", "weeks", "month", "months", "year", "years", "star", "stars", "foot", "feet",
    "acre", "acres", "inch", "metre", "meter", "wheel", "seater", "seat", "seats", "course", "piece", "point", "points",
    "step", "steps", "part", "person", "pack", "page", "pages", "hole", "holes", "storey", "story", "room", "rooms",
    "door", "man", "item", "items", "session", "lesson", "tier", "speed", "stop", "stage", "round", "lap", "laps",
}  # fmt: skip
_CUE_BEFORE = {"to", "at", "address", "from", "c/o", "deliver", "ship", "post", "send"}
# up to three place names may stand between the street and the postcode
_POSTCODE_AFTER = re.compile(r"(?:,?\s*[^\W\d_a-z][^\W\d_]*\b){0,3},?\s*\[postcode\]")
# words of a sentence or headline that are never a part of a street name here
_SENTENCE_WORDS = {
    "a", "an", "the", "to", "for", "of", "in", "on", "and", "or", "your", "our", "my", "with", "that", "this", "down",
    "up", "off", "by", "from", "more", "best", "top", "great", "ways", "reasons", "tips", "things", "rules", "ideas",
}  # fmt: skip
# the text is about a title or a comparison, not a place ("change the headline to 7 Winter Road")
_TITLE_BEFORE = {
    "title", "titled", "headline", "heading", "caption", "subject", "rename", "renamed", "change", "changed", "call",
    "called", "name", "named", "hashtag", "look", "looking", "compare", "compared", "similar", "switch", "upgrade", "add",
    "model", "product", "range", "episode", "chapter", "day", "top", "sizes", "shorten",
}  # fmt: skip
# after a street line comes punctuation, the end, or one of these; "at 3 Carbon Road bikes" is not a street line
_AFTER_STREET = {
    "a", "after", "again", "and", "as", "asap", "at", "because", "before", "but", "by", "during", "every", "first", "for",
    "from", "if", "in", "instead", "is", "near", "next", "not", "now", "on", "only", "or", "please", "since", "so", "thanks",
    "the", "then", "this", "to", "today", "tomorrow", "tonight", "too", "unless", "until", "via", "was", "when", "where",
    "which", "while", "with", "opposite", "behind",
}  # fmt: skip
_NEXT_WORD = re.compile(r"[ \t]+([^\W\d_]+)")
_WS = r"(?:[ \t\u00a0\u202f]+|[ \t]*\r?\n[ \t]*)"
_ADDRESS = re.compile(
    r"(?<![\w.])(?P<num>\d{1,4}[A-Za-z]?(?:(?:\s?[/\-\u2010-\u2015]\s?|\s(?:to|and|&)\s)\d{1,4}[A-Za-z]?)?),?"
    + _WS
    + r"(?P<name>(?:(?:St\.|[^\W\d_][\w'\u2019\-]*)"
    + _WS
    + r"){1,4}?)(?:"
    + r"(?P<street>"
    + _STREET
    + r"))\b(?![\-\u2010-\u2015'\u2019]\w)"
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
    r"\+[1-9][\d ().\-\u2010-\u2015/\u00a0\u202f]{6,22}\d"
    r"|00[1-9]\d{0,2}[ \u00a0.\-\u2010-\u2015]\d[\d ().\-\u2010-\u2015/\u00a0]{6,18}\d"
    rf"|\(?0[ \-]?\d(?:{_PSEP}*\d){{8,9}}"
    r"|\(\d{3}\)[ \u00a0]?\d{3}[ \-\u2010-\u2015.]\d{4}"
    r"|\d{3}[\-\u2010-\u2015.]\d{3}[\-\u2010-\u2015.]\d{4}"
    r")(?![\w])"
)
_DATE_IN = re.compile(r"(?<!\d)\d{1,2}[./-]\d{1,2}[./-]\d{2,4}(?!\d)")


def _address_sub(m: re.Match[str]) -> str:
    line = m.string[: m.start()].rsplit("\n", 1)[-1]
    before = [w.strip(":,;()[]\"'").lower() for w in line.split()[-6:]]
    words = [w.strip(".,").lower() for w in m.group("name").split()]
    if before and before[-1] in _NOT_ADDRESS_BEFORE:
        return m.group(0)
    if any(w in _COUNT_WORDS or w in _SENTENCE_WORDS for w in words):
        return m.group(0)
    if not all(w[0].isupper() for w in m.group("name").split()):
        return m.group(0)
    if _POSTCODE_AFTER.match(m.string, m.end()):
        return "[address]"
    cue = bool(before) and (before[-1] in _CUE_BEFORE or before[-2:] == ["address", "is"])
    nxt = _NEXT_WORD.match(m.string, m.end())
    if not cue or any(w in _TITLE_BEFORE for w in before) or (nxt and nxt.group(1) not in _AFTER_STREET):
        return m.group(0)
    return "[address]"


# "Z3 2GB", "Z14 5HP", "Z18 5AH", "Z2 4TH": a model or a size, not a postcode (a real one that ends so is missed)
_UNIT_ENDINGS = {
    "GB", "TB", "PB", "DB", "EB", "HZ", "HP", "WD", "PT", "FT", "PX", "LB", "PP", "PL", "PS", "YD", "AH", "WH", "HR", "UP",
    "ST", "ND", "RD", "TH", "ED", "BN", "SQ", "XL", "XS",
}  # fmt: skip


def _postcode_sub(m: re.Match[str]) -> str:
    area = m.group(1)
    if m.group(4) in _UNIT_ENDINGS or not (area in _AREAS or area.startswith("Z")):
        return m.group(0)
    if not m.group(2) and not _POSTCODE_WORD.search(m.string[max(0, m.start() - 20) : m.start()]):
        return m.group(0)
    return "[postcode]"


def _marked(m: re.Match[str], placeholder: str) -> str:
    """`placeholder` for an address, with "[name]" kept before it when a listed name typed as words ran into it."""
    return f"[name] {placeholder}" if _SPACED in m.group(0) else placeholder


def _email_sub(m: re.Match[str]) -> str:
    # "git@host:owner/repo.git" is where a repository lives, not somebody's address
    if m.group(0).startswith("git@") and m.string[m.end() : m.end() + 1] == ":":
        return m.group(0)
    return _marked(m, "[email]")


def _domain_sub(m: re.Match[str]) -> str:
    s = m.group(0)
    labels = s.split("/", 1)[0].split(".")
    two = ".".join(labels[-2:])
    if any(c in s for c in _MARKS):  # a listed name in a host name: no code name, so .org and .net count too
        ok = labels[-1] in _TLDS | _CUED_TLDS or two in _TLDS
    elif labels[-1] in _CUED_TLDS:
        ok = bool(_SITE_BEFORE.search(m.string[max(0, m.start() - 40) : m.start()]))
    else:
        ok = two in _TLDS or (labels[-1] in _TLDS and labels[0] not in _CODE_OBJECTS)
    return _marked(m, "[url]") if ok else s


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


# a number after one of these words is a code, not a telephone number ("SKU 0161-496-0789", "order no. 07700 900461")
_CODE_BEFORE = re.compile(
    r"\b(?:isbn(?:-?1[03])?|issn|sku|part|ref|reference|order|invoice|batch|model|serial|id|item|product|barcode|ean|upc"
    r"|tracking|ticket|version|lot|asset|parcel|booking|docket|catalogue|code)s?"
    r"(?:[ \t]*(?:no\.?|nos\.?|number|num|code|id|is|#|:|=))*[ \t:#=]*$",
    re.I,
)
# a 3-3-4 number without brackets is a part number as often as a US telephone number, so it needs one of these before it
_CALL_BEFORE = re.compile(
    r"\b(?:call|ring|phone|telephone|tel|mobile|cell|fax|text|whatsapp|dial)\b(?:[ \t:]+[^\W\d_]+){0,3}[ \t:(]*$", re.I
)


def _uk_shape(s: str, digits: str) -> bool:
    """A number that starts 0: 10 or 11 digits in the groups a UK telephone number is written in."""
    groups = [g for g in re.split(r"\D+", s) if g]
    if digits[1] not in "1235789" or digits.startswith("0123456789") or _DATE_IN.search(s):
        return False
    if len(groups) == 1:
        return len(digits) == 11
    if groups[0] == "0":  # "0 7700 900123", but "0 100 200 300 400" is a scale
        return len(groups[1]) >= 4 or groups[1] == "7"
    if all(len(g) <= 2 for g in groups):  # "01 02 03 04 05"
        return False
    return len(digits) == 11 or (len(digits) == 10 and len(groups) > 2)


def _phone_sub(m: re.Match[str]) -> str:
    s = m.group(0).strip()
    before = m.string[max(0, m.start() - 60) : m.start()]
    digits = re.sub(r"\D", "", s)
    if s.startswith("+"):
        ok = 8 <= len(digits) <= 15 and not re.search(r"[ .\u00a0\u202f]000[ .\u00a0\u202f]000$", s)
    elif _CODE_BEFORE.search(before) or _isbn10(s):
        ok = False
    elif s.startswith("00"):
        ok = 12 <= len(digits) <= 17
    elif s.lstrip("(").startswith("0"):
        ok = _uk_shape(s, digits)
    else:
        ok = len(digits) == 10 and (s.startswith("(") or bool(_CALL_BEFORE.search(before)))
    return "[phone]" if ok else m.group(0)


# between the parts of a listed name: white space (also a line break), apostrophes and primes, every hyphen and dash,
# minus, soft hyphen, underscore, full stop, slash, backslash, plus and the middle dots
_SEPCHARS = (
    r"\s'\u2018\u2019\u201b\u02bb\u02bc\u2032`\u00b4\-\u058a\u2010-\u2015\u2212\u2053\u2e3a\u2e3b\u301c\u30a0\u00ad"
    r"_./\\+\u00b7\u2027\u2219\u30fb\x00"
)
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
        if ends and (unicodedata.combining(c) or unicodedata.category(c) in ("Cf", "Mn", "Me")):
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


# words that stand between two names in a sentence and are never a middle name ("Anna and Smith", "ANNA TO SMITH")
_SENTENCE = """
    and or nor but to for from with without the an of at in on by is are was were be been has have had would can
    could should might must does did do then than when while if as not no vs versus via per after before about asked
    told said says met meets called calls emailed emails sent sends wrote writes thanked thanks thank hi hello re cc
    bcc also both either plus into over under his her their our your my its this that these those who whom where
    which until since because too joined left helped saw sees likes
"""
_NOT_MIDDLE = frozenset(_SENTENCE.split())
_BUSINESS_WORDS = {"and", "of", "the", "for", "at", "to", "my", "our"}
_LETTERS = r"[^\W\d_]"
_BREAK = re.compile(r"\r\n|[\n\r\v\f\x85\u2028\u2029]")
_GLUE = re.compile(r"[_\-.\u2010-\u2015\u2212]?")


def _words(name: str) -> list[str]:
    """The words of a listed name: cut at white space, and after an initial's full stop ("J.Quabbenhurst")."""
    return [w for w in re.sub(r"\b([^\W\d_])\.(?=\S)", r"\1. ", name).split() if any(c.isalpha() for c in w)]


class NamePattern:
    """The names you listed: exact. A name matches whatever the case, with accents folded ("Léontine" is also
    "Leontine", typed as one letter or as a letter and a combining accent), ß/æ/þ and the like as their
    plain letters, and any run of white space (a line break too), apostrophe (' ’ ʼ and the like), hyphen,
    dash, underscore or full stop between the parts of a name, or none ("Anne-Marie", "Anne Marie", "Annemarie",
    "Wendeline J. Quabbenhurst" and "Wendeline J Quabbenhurst"). A name matches wherever it is not next to a letter:
    `_`, digits, `/`, `.`, `@` and the like end it ("invoice_quorrina_velsthwaite.pdf", "@QuorrinaVelsthwaite2"), and
    so does a change from a lower-case letter to a capital ("sendQuorrinaVelsthwaite", "QuorrinaVelsthwaiteInvoice").
    Letters on either side with no such change keep a different word apart ("Annabelle" is not "Anna").

    A name of two words or more also matches without its middle words, and with one or two middle names or initials that
    are not in the list: "Wendeline Quabbenhurst", "Wendeline J. Quabbenhurst" and "Wendeline Jane Quabbenhurst" are one
    name, whichever is listed. `_middle_ok` keeps ordinary words between two names apart ("Wendeline and Quabbenhurst").
    `sub` replaces a match in the original text."""

    def __init__(self, names: list[str]) -> None:
        def rx(word: str) -> str:
            # a camel-case mark may sit anywhere inside a token ("lÉontine" typed with a capital in the middle)
            tokens = [t for t in _SEP.split(fold_text(word)) if t]
            return rf"[{_SEPCHARS}]*".join(CAMEL_OPT.join(re.escape(c) for c in t) for t in tokens)

        exact = [r for r in map(rx, names) if r]
        gap = rf"[{_SEPCHARS}]"
        ends: dict[str, None] = {}  # first and last word of each name of two words or more
        for n in names:
            words = _words(n)
            if len(words) < 2 or any(fold_text(w) in _BUSINESS_WORDS for w in words) or "&" in n:
                continue  # "The Old Bakery", "Crumb & Co": a business, matched as listed only
            a, b = rx(words[0]), rx(words[-1])
            if a and b:
                ends[rf"{a}(?:{gap}*|(?P<m>(?:{gap}+{_LETTERS}+){{1,2}}{gap}+|{gap}+{_LETTERS})){b}"] = None
        edge = rf"(?<!{_LETTERS})(?:%s)(?!{_LETTERS})"
        self._rx = re.compile(edge % "|".join(exact)) if exact else None
        self._loose = [re.compile(edge % p) for p in ends]

    @staticmethod
    def _middle_ok(text: str, folded: str, starts: list[int], ends: list[int], m: re.Match[str]) -> bool:
        """Whether the words between a first and a last name are middle names or initials, going by how they are typed:
        single letters, or words with a capital (or all three in lower case) that are not ordinary sentence words, with
        plain white space, a hyphen, an underscore or nothing between them."""
        a, b = m.span("m")
        low = text[starts[m.start()]].islower() and text[starts[b]].islower()
        prev, initial, breaks, full = ends[a - 1], False, 0, False
        for w in [*re.finditer(_LETTERS + "+", folded[a:b]), None]:
            x, y = (a + w.start(), a + w.end()) if w else (b, b)
            sep = "".join(c for c in text[prev : starts[x]] if unicodedata.category(c) != "Cf")
            glued = not sep
            if initial and sep.startswith("."):
                sep = sep[1:]
            if (sep.strip() and sep != sep.strip()) or not _GLUE.fullmatch(sep.strip()):
                return False
            breaks += len(_BREAK.findall(sep))
            if w is None:
                # "Anna BLake" is another surname; "AnnaBLake" typed as three parts has a capital and a small letter
                return breaks <= (1 if full else 3) and bool(
                    not glued
                    or not initial
                    or folded[x - 1] == CAMEL
                    or (
                        folded[x - 2] == CAMEL
                        and text[prev - 1].isupper()
                        and text[starts[x]].isupper()
                        and text[starts[x + 1]].islower()
                    )
                )
            prev, initial = ends[y - 1], y - x == 1
            if not initial:
                full = True
                if folded[x:y] in _NOT_MIDDLE or (text[starts[x]].islower() and not low):
                    return False
        return False  # pragma: no cover - the loop always returns at its last round

    def spans(self, text: str) -> list[tuple[int, int]]:
        """Where the listed names stand in `text`, in order, overlaps joined."""
        folded, starts, ends = _fold_marks(text, camel=True)
        found = [(m.start(), m.end()) for m in self._rx.finditer(folded)] if self._rx else []
        for rx in self._loose:
            pos = 0
            while m := rx.search(folded, pos):
                if m.group("m") is None or self._middle_ok(text, folded, starts, ends, m):
                    found.append(m.span())
                    pos = m.end()
                else:
                    pos = m.start() + 1
        out: list[tuple[int, int]] = []
        for a, b in sorted((starts[a], ends[b - 1]) for a, b in found):
            if out and a < out[-1][1]:
                out[-1] = (out[-1][0], max(b, out[-1][1]))
            else:
                out.append((a, b))
        return out

    def sub(self, repl: str | Callable[[str], str], text: str) -> str:
        """`text` with every listed name replaced by `repl`, or by `repl(the name as typed)`."""
        out: list[str] = []
        pos = 0
        for a, b in self.spans(text):
            out += [text[pos:a], repl if isinstance(repl, str) else repl(text[a:b])]
            pos = b
        return "".join([*out, text[pos:]])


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


def mark_names(text: str, pattern: NamePattern | None) -> str:
    """`text` with each listed name replaced by one marker character. Names go first, so that no other pattern can take
    a part of one and leave the rest."""
    if pattern is None:
        return text
    text = text.replace(_GLUED, "").replace(_SPACED, "")
    return pattern.sub(lambda n: _SPACED if any(c.isspace() for c in n) else _GLUED, text)


def unmark_names(text: str) -> str:
    return text.replace(_GLUED, "[name]").replace(_SPACED, "[name]")


def redact_patterns(text: str) -> str:
    """The best-effort net: emails, web addresses, UK postcodes, street lines, amounts with a currency marker and phone
    numbers, in a text whose names are marked."""
    out = _EMAIL.sub(_email_sub, text)
    out = _URL.sub(lambda m: _marked(m, "[url]"), out)
    out = _DOMAIN.sub(_domain_sub, out)
    out = _POSTCODE.sub(_postcode_sub, out)
    out = _ADDRESS.sub(_address_sub, out)
    out = _MONEY.sub(_money_sub, out)
    out = _POUNDS.sub(lambda m: m.group("cue") + "[amount]", out)
    return _PHONE.sub(_phone_sub, out)


def redact(text: str, names: Iterable[str] | NamePattern | None = None) -> str:
    """Replace the listed names (exact), then what the best-effort net finds."""
    if len(text) > MAX_REDACT_CHARS:
        cut = MAX_REDACT_CHARS
        while cut < len(text) and cut < MAX_REDACT_CHARS + 500 and not text[cut - 1].isspace():
            cut += 1  # never cut inside an email address, a number or a name
        text = text[:cut] + " ..."
    pattern = names if isinstance(names, NamePattern) else compile_names(names or [])
    out = redact_patterns(mark_names(text, pattern))
    return unmark_names(out) if pattern is not None else out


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
