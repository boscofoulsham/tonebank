"""Plain-ASCII forms of Latin letters, so a name typed with or without its accents is one name.

NFKD alone drops combining marks (é, č, å) but leaves the letters that do not decompose (ø, ł, æ, đ, ß, œ, þ, ı).
This table covers those, for every letter of Latin-1 and Latin Extended-A.
"""

from __future__ import annotations

import re
import unicodedata

_TABLE = str.maketrans(
    {
        "Ø": "O", "ø": "o", "Ł": "L", "ł": "l", "Æ": "AE", "æ": "ae", "Đ": "D", "đ": "d", "Ð": "D", "ð": "d",
        "ß": "ss", "ẞ": "SS", "Œ": "OE", "œ": "oe", "Þ": "TH", "þ": "th", "ı": "i", "Ħ": "H", "ħ": "h",
        "Ŀ": "L", "ŀ": "l", "Ŋ": "N", "ŋ": "n", "Ŧ": "T", "ŧ": "t", "ĸ": "k", "ŉ": "'n", "ſ": "s",
    }
)  # fmt: skip


_COMBINING = re.compile("[\u0300-\u036f\u1ab0-\u1aff\u1dc0-\u1dff\u20d0-\u20ff\ufe20-\ufe2f]")


def ascii_letters(s: str) -> str:
    """`s` with accents removed and non-decomposing Latin letters transliterated ("Østby" -> "Ostby")."""
    if s.isascii():
        return s
    # the table twice: "Ǿ" only becomes a letter of the table ("Ø" and an accent) once it is taken apart
    return _COMBINING.sub("", unicodedata.normalize("NFKD", s.translate(_TABLE)).translate(_TABLE))


# the other ways a name with these letters is commonly typed without them: German ae/oe/ue, Nordic aa/oe/ae, and the
# digraphs of South Slavic and Czech names (đ -> dj, č -> ch)
_ALTERNATIVES = [
    str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue"}),
    str.maketrans({"å": "aa", "Å": "Aa", "ø": "oe", "Ø": "Oe", "æ": "ae", "Æ": "Ae"}),
    str.maketrans(
        {"č": "ch", "Č": "Ch", "š": "sh", "Š": "Sh", "ž": "zh", "Ž": "Zh", "đ": "dj", "Đ": "Dj", "ć": "c", "Ć": "C"}
    ),
]


def spellings(s: str) -> list[str]:
    """`s` as plain letters first, then each alternative transliteration that differs (a name with đ gives a plain d
    form and a dj form; "Müller" gives "Muller" and "Mueller")."""
    plain = ascii_letters(s)
    out = [plain]
    if s.isascii():
        return out
    for table in _ALTERNATIVES:
        alt = ascii_letters(s.translate(table))
        if alt not in out:
            out.append(alt)
    return out
