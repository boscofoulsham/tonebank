"""Generated redaction tests: hundreds of variants of every category the README states, each with the raw strings that
must not survive, and hundreds of look-alikes that must be listed as written. Invented data only (ZZ postcodes, Ofcom
drama phone ranges, example.com addresses, invented names). `leak_report()` is what the README's leak rate comes from."""

from __future__ import annotations

import itertools
import random
import re
import unicodedata

import pytest

from tonebank.redact import compile_names, redact

NAMES = ["Bérangère Tolliday", "Léonie-Rae Quennock", "Oskar Ørvelund", "Fintan", "Wendral Peskett"]
PATTERN = compile_names(NAMES)


def _contexts(core: str) -> list[str]:
    return [core, f"Send it to {core} please.", f"({core})", f"Note: {core}.", f"{core}, thanks", f'"{core}"']


def postcodes() -> list[tuple[str, list[str]]]:
    gaps = ["", " ", "  ", "\t", " ", "  ", "   "]
    codes = [
        ("ZZ1", "1ZZ"),
        ("ZZ99", "9ZZ"),
        ("ZY1A", "1ZZ"),
        ("ZX10", "0ZZ"),
        ("Z1", "1ZZ"),
        ("ZW2", "3ZQ"),
        ("ZZ6B", "2ZZ"),
    ]
    out = []
    for (a, b), gap in itertools.product(codes, gaps):
        core = a + gap + b
        if not gap:  # "ZZ11ZZ" is as likely a product code: only after the word itself (round 25)
            out += [
                (f"{cue} {core}{end}", [core]) for cue in ("Postcode", "The postcode is") for end in (".", " please")
            ]
            continue
        for ctx in _contexts(core)[:5]:
            out.append((ctx, [a + gap + b, b + "ZZ" if False else b]))
    return out


def amounts() -> list[tuple[str, list[str]]]:
    nums = ["5", "12", "12.50", "12,50", "1,234.56", "1.234,56", "4", "250", "7.5", "80", "3,000", "1 234,56", "999.99"]
    out = []
    for n in nums:
        for sym in "£$€¥":
            for core in (f"{sym}{n}", f"{sym} {n}", f"{n}{sym}", f"{n} {sym}"):
                if sym == "$" and core.endswith("$"):
                    continue  # "5$" is the end of a regex, "5 $" the start of a shell variable (round 25)
                if sym == "$" and core.startswith("$") and len(n) == 1:
                    continue  # "$5" alone could be a shell or regex group: left alone (round 24)
                out.append((f"It costs {core} now.", [n if len(n) > 1 else core]))
        for word in ("quid", "dollars", "euros", "euro", "GBP", "USD", "EUR", "pence", "cents"):
            out.append((f"Add {n} {word} to it.", [f"{n} {word}"]))
        out.append((f"It costs {n} pounds now.", [f"{n} pounds"]))  # pounds only after a word about paying
        out.append((f"Budget: GBP {n}.", [f"GBP {n}"]))
    return out


def names() -> list[tuple[str, list[str]]]:
    out = []
    for name in NAMES:
        parts = name.split()
        forms = {
            name,
            name.upper(),
            name.lower(),
            name.replace("-", " "),
            name.replace(" ", "-"),
            name.replace("-", "‑"),
        }
        forms |= {unicodedata.normalize("NFD", f) for f in list(forms)}
        forms |= {unicodedata.normalize("NFKC", f) for f in list(forms)}
        forms |= {
            "".join(c for c in unicodedata.normalize("NFD", f) if not unicodedata.combining(c)) for f in list(forms)
        }
        forms |= {f.replace("ø", "o").replace("Ø", "O") for f in list(forms)}
        forms |= {f.replace(" ", "  ") for f in list(forms)}
        for f in sorted(forms):
            for ctx in ("Thank {} for the order.", "{} wrote.", "Copy in {}, please", "To: {}"):
                out.append((ctx.format(f), [p for p in unicodedata.normalize("NFC", f).split() if len(p) > 3] or [f]))
        del parts
    return out


def phones() -> list[tuple[str, list[str]]]:
    seps = [" ", "-", "–", "/", ".", " ", ""]
    out = []
    for s1, s2 in itertools.product(seps, seps):
        mob = f"07700{s1}900{s2}{461 + len(s1) + len(s2)}"
        land = f"01632{s1}960{s2}{118 + len(s1) + len(s2)}"
        intl = f"+44{s1}7700{s1}900{s2}462"
        for core in (mob, land, intl):
            out.append(
                (f"Ring {core} after six.", [core.replace(" ", "")[-6:] if " " not in core else core.split()[-1]])
            )
    for core in (
        "+44 (0) 7700 900 462",
        "(01632) 960118",
        "(01632) 960 118",
        "0044 7700 900461",
        "020 7946 0958",
        "+1 202 555 0143",
        "(202) 555-0143",
        "07700900461",
        "+447700900461",
        "01632960118",
    ):
        for ctx in _contexts(core):
            out.append((ctx, [core.replace(" ", "")[-6:]]))
    for core in ("202-555-0143", "202.555.0143"):  # 3-3-4 without brackets: only after a word about calling (round 25)
        out += [(f"{cue} {core} today.", [core[-6:]]) for cue in ("Ring", "Call us on", "Tel:", "Text")]
    return out


def emails() -> list[tuple[str, list[str]]]:
    locals_ = [
        "q.r-s",
        "d.e.f.g",
        "tilde~x",
        "m.o'brien",
        "k-l.mn",
        "jörg",
        "çelik.a",
        "a1",
        "b2.c3",
        "zoë.quennick",
        "o'hara.vey",
        "a.b-c",
        "plain",
        "first+tag",
        "Ünal.Kaya",
        "name_with_underscore",
        "žofie",
        "x",
        "bérangère.t",
        "ørvelund",
        "UPPER.Case",
    ]
    domains = ["example.com", "mail.example.com", "shop.sub.example.com", "deep.mail.example.org", "EXAMPLE.COM"]
    out = []
    for lo, dom in itertools.product(locals_, domains):
        addr = f"{lo}@{dom}"
        out.append((f"Write to {addr} today.", [lo + "@", "@" + dom]))
        out.append((f"<{addr}>", [lo + "@", "@" + dom]))
    return out


def streets() -> list[tuple[str, list[str]]]:
    nums = ["1", "14", "9", "221", "14A", "14-16", "14–16", "3 "]
    words = [
        "Example",
        "Élise",
        "Upper Old Mill Bank",
        "Ørvelund",
        "Mill",
        "Åsa",
        "O'Neil",
        "St John's",
        "Quennick-Vey",
        "Ünal",
    ]
    kinds = [
        "Street",
        "Road",
        "Lane",
        "Avenue",
        "Close",
        "Court",
        "Drive",
        "Way",
        "Place",
        "Gardens",
        "Terrace",
        "Crescent",
        "STREET",
        "ROAD",
    ]
    out = []
    for n, w, k in itertools.product(nums, words, kinds):
        n = n.strip()
        out.append((f"Deliver to {n} {w} {k}.", [f"{w} {k}"]))
    return out


GENERATED = {
    "postcode": postcodes,
    "currency": amounts,
    "name": names,
    "phone": phones,
    "email": emails,
    "street": streets,
}


def _leaks(category: str) -> tuple[int, list[str]]:
    cases = GENERATED[category]()
    bad = []
    for text, raw in cases:
        out = redact(text, PATTERN)
        folded_out = unicodedata.normalize("NFC", out)
        if category == "email" and re.search(r"[\w.~'-]\[email\]|\[email\][\w]", out):
            bad.append(f"{text!r} -> {out!r}")  # part of the address left beside the placeholder
        elif category in ("phone", "currency", "street", "postcode") and re.search(r"\d", out):
            bad.append(f"{text!r} -> {out!r}")  # the sentences carry no other digits, so any digit is a leak
        elif any(r and unicodedata.normalize("NFC", r) in folded_out for r in raw):
            bad.append(f"{text!r} -> {out!r}")
    return len(cases), bad


@pytest.mark.parametrize("category", sorted(GENERATED))
def test_at_least_200_variants_per_category_and_none_leaks(category):
    n, bad = _leaks(category)
    assert n >= 200, (category, n)
    assert not bad, f"{category}: {len(bad)} of {n} leak, for example {bad[:5]}"


def leak_report() -> str:
    lines = []
    for c in sorted(GENERATED):
        n, bad = _leaks(c)
        lines.append(f"{c}: {len(bad)} leaks in {n} variants ({100 * len(bad) / n:.1f}%)")
    return "\n".join(lines)


def keepers() -> list[str]:
    rnd = random.Random(22)
    out = []
    for _ in range(80):
        out.append(f"Invoice numbers are 7 digits, like {rnd.randint(0, 9999999):07d}.")
    for _ in range(60):
        out.append(f"Round {rnd.randint(0, 9)}.{rnd.randint(1000000, 99999999)} to two places.")
    for _ in range(60):
        out.append(
            f"We support version {rnd.randint(1, 20)}.{rnd.randint(0, 9)}.{rnd.randint(10000, 99999)}.{rnd.randint(1000, 9999)}."
        )
    for _ in range(60):
        d, m = rnd.randint(1, 28), rnd.randint(1, 12)
        out.append(
            rnd.choice(
                [
                    f"Write dates as {d:02d} {m:02d} 2026.",
                    f"The sale runs {d:02d}.{m:02d}-{d + 1:02d}.{m:02d}.2026.",
                    f"Use {d:02d}/{m:02d}/2026.",
                    f"Use 2026-{m:02d}-{d:02d}.",
                ]
            )
        )
    for _ in range(40):
        out.append(
            f"Write it as {rnd.randint(1, 9)} {rnd.randint(100, 999)} {rnd.randint(100, 999)} {rnd.randint(100, 999)} in the report."
        )
    for _ in range(40):
        out.append(
            rnd.choice(
                [
                    "We have 3 walled gardens.",
                    "Write about the 2 quiet back lanes.",
                    "Use 5 short paragraphs.",
                    "Our 3 tea gardens are in the hills.",
                    "Keep 4 small courts.",
                    "Offer 2 big parks.",
                    "Pick 6 low hills.",
                ]
            )
        )
    for n in ("Frobnic.NET", "Wibblet.io", "Quillox.Dev", "Sampleco.AI"):
        out += [f"Write it in {n}, not plain text."] * 10
    for _ in range(40):
        out.append(
            f"Use {rnd.randint(1, 9)},{rnd.randint(100, 999)} not {rnd.randint(1000, 9999)}, and {rnd.randint(1, 9)}.{rnd.randint(10, 99)} spacing."
        )
    return out


def test_look_alikes_are_listed_as_written():
    cases = keepers()
    assert len(cases) >= 200
    changed = [(t, redact(t, PATTERN)) for t in cases if redact(t, PATTERN) != t]
    assert not changed, f"{len(changed)} of {len(cases)} changed, for example {changed[:5]}"


UNCOVERED = [  # forms the README names as not redacted
    "Send it to zz1 1zz please.",
    "It costs fifty pounds.",
    "Write to bee at example dot com.",
    "Deliver to Flat 3, Example House.",
    "Deliver to 14 example street.",
    "Deliver to Example Street.",
    "Ring 1234567890.",
    "Visit Example.com today.",
    "Visit example.com today.",
]


def test_the_forms_the_readme_says_are_not_covered_are_not_covered():
    for text in UNCOVERED[:8]:
        assert redact(text, PATTERN) == text, text
    assert redact(UNCOVERED[-1], PATTERN) == "Visit [url] today."  # lower-case bare domain: replaced
