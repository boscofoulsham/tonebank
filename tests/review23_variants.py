"""The review-23 redaction variants (written by the reviewer, not by me): 295 variants that the README says are covered
("stated"), the forms it says are not ("unstated") and 30 strings that must come out as written ("keep"). Each runs as one
chat through `harvest`; a variant leaks when any fragment of its secret survives in a listed line or in a chat title.
One edit to the reviewer's list: two invented addresses ending in a two-part UK ending use `.org.uk` (the repository
keeps one spelling of invented addresses)."""

import unicodedata

NAMES = [
    "Ysmaray Marrastin",
    "Pellavine Vashby-Crane",
    "Sévranne Ďurkovel",
    "Wendeline J. Quabbenhurst",
    "Þórvalda Quenbeck",
    "Ilvessa D'Arcavel",
    "Ærlinde Gauvrey",
    "Ottwin Quaßmeyer",
]
V = []  # (category, kind, text, secrets)


def add(cat, kind, text, secrets=()):
    V.append((cat, kind, text, list(secrets)))


# ---------------- postcodes (stated: capitals, any white space between halves)
for core in ["ZZ1 1ZZ", "ZZ9 4ZZ", "ZY10 2ZZ", "Z9 9ZW"]:
    a, b = core.split()
    for ctx in [
        "Postcode:{c}, ok.",
        "Ship to [{c}].",
        "Zones {c}/ZZ7 7ZZ.",
        "{c};ZZ8 8ZZ is next.",
        "Return label: {c}🙂",
        "It's {c}'s depot.",
        "Use {c} for the depot.",
        "{x} {y} on the label.",
        "{x}\t\t{y} on the box.",
    ]:
        t = ctx.format(c=core, x=a, y=b)
        add("postcode", "stated", t, [a, b, "ZZ7", "ZZ8"] if ("ZZ7" in t or "ZZ8" in t) else [a, b])
for t in ["Ship to zz1 1zz today.", "Ship to Zz1 1Zz today.", "Ship to ZZ1-1ZZ today.", "Ship to ZZ1​1ZZ today."]:
    add("postcode", "unstated", t, ["zz1", "1zz", "ZZ1", "1ZZ"])
# ---------------- phones (stated: UK 0 + 10/11 digits in groups; + or 00 with 8-15 digits; 3-3-4 brackets/hyphens)
for core in [
    "07 700 900 461",
    "0 7700 900 461",
    "077 009 00461",
    "020 7946 00 18",
    "07700 90 04 61",
    "07700 – 900 461",
    "(07700) 900461",
    "01632 / 960 118",
    "020-7946-0018",
    "+44 (0)20 7946 0018",
    "+44 07700 900461",
    "0044-7700-900461",
    "+44 77 00 90 04 61",
    "07700 900 461",
    "0161 496 0000",
]:
    for ctx in ["Ring {c} after six.", "Mobile:{c}", "({c})", "Call: {c}; thanks"]:
        add(
            "phone",
            "stated",
            ctx.format(c=core),
            [d for d in core.replace("(", " ").replace(")", " ").split() if any(ch.isdigit() for ch in d)],
        )
for t in ["Ring 07700 900461x2 now.", "Ring 202 555 0143 now.", "Ring (0)7700 900461 now."]:
    add("phone", "unstated", t, ["900461", "0143", "7700"])
# ---------------- emails (stated)
for addr in [
    "tom&jerry@example.com",
    "first=last@example.com",
    "a/b@example.com",
    "info.marrastin@www.example.com",
    "o'neill.k@shop.example.org",
    "ÉLODIE.V@EXAMPLE.COM",
    "x.y-z@mail2.example.org",
    "kæmpe@example.com",
    "a%b+c@example.com",
    "zoë_q@sub.example.com",
]:
    lo, dom = addr.split("@")
    for ctx in ["Write to {a} today.", "mailto:{a}", "`{a}`", "Email:{a}."]:
        add(
            "email",
            "stated",
            ctx.format(a=addr),
            [p for p in lo.replace("&", " ").replace("=", " ").replace("/", " ").split() if len(p) > 1] + ["example"],
        )
for t in ["Write to anna @ example.com today.", "Write to anna at example dot com today."]:
    add("email", "unstated", t, ["anna"])
# ---------------- listed names (stated: any case, accents precomposed or combining, space/hyphen/apostrophe between)
forms = [
    "þórvalda quenbeck",
    "ÞÓRVALDA QUENBECK",
    "ærlinde gauvrey",
    "ÆRLINDE GAUVREY",
    "OTTWIN QUASSMEYER",
    "OTTWIN QUAẞMEYER",
    "ottwin quaßmeyer",
    "Ilvessa D’Arcavel",
    "Ilvessa DArcavel",
    "Ilvessa D Arcavel",
    "Ilvessa Dʼ Arcavel",
    "Ilvessa DʼArcavel",
    "ilvessa d'arcavel",
    "Pellavine Vashby‐Crane",
    "Pellavine Vashby – Crane",
    "Wendeline J. Quabbenhurst",
    "WENDELINE J. QUABBENHURST",
    "Pellavine\nVashby-Crane",
    unicodedata.normalize("NFD", "SÉVRANNE ĎURKOVEL"),
    "sevranne-durkovel",
    "Ysmaray  Marrastin",
    "YsmarayMarrastin",
]
for f in forms:
    for ctx in ["Thank {n} for the order.", "{n} wrote back.", "To: {n}"]:
        parts = [
            p
            for p in unicodedata.normalize("NFC", f)
            .replace("\n", " ")
            .replace("’", " ")
            .replace("ʼ", " ")
            .replace("'", " ")
            .replace("-", " ")
            .replace("‐", " ")
            .replace("–", " ")
            .split()
            if len(p) > 3
        ]
        add("name", "stated", ctx.format(n=f), parts or [f])
for f in [
    "Wendeline J Quabbenhurst",
    "Thorvalda Quenbeck",
    "Aerlinde Gauvrey",
    "Ottwin Quassmeyer",
    "Ilvessa D`Arcavel",
    "Pellavine Vashby­Crane",
    "Pellavine Vashby−Crane",
    "@ysmaray_marrastin",
    "the Marrastins",
    "Y. Marrastin",
]:
    add(
        "name",
        "unstated",
        f"Thank {f} for the order.",
        [
            p
            for p in f.replace("`", " ")
            .replace("­", " ")
            .replace("−", " ")
            .replace("_", " ")
            .replace("@", " ")
            .replace(".", " ")
            .split()
            if len(p) > 3
        ],
    )
# ---------------- street lines (stated: number or range, 1-4 capitalised name words, capitalised listed street word)
for core in [
    "14 St. Quellith's Road",
    "3 St. Example Lane",
    "14/2 Example Street",
    "14 to 16 Example Street",
    "221B Example Rise",
    "7 Example-on-Sea Road",
    "12 The Old Example Mews",
    "9 Mc Example Close",
    "40 Ëxample Grove",
    "5 EXAMPLE PARADE",
]:
    for ctx in ["Deliver to {c}.", "Address:{c}, please", "({c})"]:
        words = [w for w in core.replace(".", " ").replace("/", " ").split()]
        add(
            "street",
            "stated",
            ctx.format(c=core),
            [w for w in words if w[0].isdigit()] + [w for w in words[1:-1] if len(w) > 3 and w[0].isupper()],
        )
for t in ["Deliver to 14 Example Wharf.", "Deliver to 14 the Example Close.", "Deliver to Example Street 14."]:
    add("street", "unstated", t, ["14", "Example"])
# ---------------- amounts (stated: £ $ € ¥ before or after, gbp/usd/eur before, words after, 50p)
for core in [
    "12 500 €",
    "€ 12 500",
    "£1 000 000",
    "1 250 €",
    "£12 500",
    "¥ 1 200",
    "£12 500",
    "12 500 €",
    "£5–10",
    "£5-10",
    "€.50",
    "£5k–£8k",
    "GBP 1 200",
    "1 200 euros",
    "3 000 pounds",
]:
    for ctx in ["It costs {c} now.", "Budget:{c}", "({c} max)"]:
        add(
            "amount",
            "stated",
            ctx.format(c=core),
            [
                d
                for d in core.replace("–", " ")
                .replace("-", " ")
                .replace(" ", " ")
                .replace(" ", " ")
                .replace(".", " ")
                .split()
                if any(ch.isdigit() for ch in d)
            ],
        )
for t in ["It costs fifty quid now.", "It costs 1,5 Mio. € now.", "It costs 5 CHF now."]:
    add("amount", "unstated", t, ["5"])
# ---------------- web addresses (stated: scheme, www., bare lower-case with a listed ending)
for core in [
    "HTTPS://EXAMPLE.COM/PATH",
    "WWW.EXAMPLE.COM",
    "ftp://files.example.com",
    "example.com/booking?id=5",
    "shop.example.org.uk",
    "http://192.0.2.10/admin",
]:
    for ctx in ["See {c} today.", "Link:{c}", "({c})"]:
        add("url", "stated", ctx.format(c=core), ["example", "192.0.2.10"])
for core in ["ysmaray.me", "plimquist.studio", "drevaline.blog", "varnholt.us", "school.ac.uk", "bit.ly/x7k"]:
    add("url", "unstated", f"See {core} today.", [core.split(".")[0]])
# ---------------- must be kept as written (not covered by the README)
for t in [
    "Export videos at 1080p.",
    "Use 720p for previews.",
    "Send the logo.ai file.",
    "Rename main.cc today.",
    "Save it as model.pt please.",
    "Park on Level 4 Car Park.",
    "Our V8 4WD tours start at nine.",
    "Hours are 9.30-17.30.",
    "Hours are 0930–1730.",
    "Sort code style is 12-34-56.",
    "Aspect ratio is 16:9.",
    "ISBN 978-1-234-56789-0 is the guide.",
    "Dates as 2026-12-12 or 12/12/2026.",
    "Version v10.0.19045 only.",
    "Score it +3 to +5.",
    "Write 'p.m.' not 'pm'.",
    "Use 12pt type.",
    "Tag us @plimquistsoaps.",
    "Write e.g. and i.e. without commas.",
    "Install pkg@2.0.1 first.",
    "Use the A4 2PP layout.",
    "Rooms 101 and 102 are booked.",
    "Call it Example Street Fair.",
    "Use 3 Short Paragraphs.",
    "Steps: 1 2 3 4 5 6 7 8 9 0.",
    "Write 1 000 000 as one million.",
    "We ship 7 days a week.",
    "Use colour, not color.",
    "Keep under 200 words.",
    "Invoice INV-0071234 is paid.",
]:
    add("keep", "keep", t)


def fold(s):
    return "".join(c for c in unicodedata.normalize("NFKD", s.casefold()) if not unicodedata.combining(c))
