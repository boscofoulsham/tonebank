"""The review-24 redaction variants (written by the reviewer, not by me): the listed-name forms (335 stated, 48 glued to
an underscore or a digit, 59 unstated), the best-effort forms the README says are covered ("best-stated", 224) and not
covered ("best-unstated", 10), and 45 ordinary strings that must come out as written ("keep"). Each runs as one chat
through `harvest`, with its text also in the chat title. Taken from the reviewer's probe script with its harness
removed (the lists are the reviewer's own; only the formatting was changed)."""

import re
import unicodedata

NAMES = [
    "Quorrina Velsthwaite",
    "Brannoch O'Dwyll-Tarrance",
    "Žoravka Květchrová",
    "Eulavine Brøgsted-Vane",
    "Nüvelle Ostrakaß",
    "Ciarnavelle Mac Giollavane",
    "Tobrin K. Frennwick",
    "Åsvelde Þrymvold",
]
SPECIAL = str.maketrans(
    {"ß": "ss", "ẞ": "SS", "æ": "ae", "Æ": "AE", "þ": "th", "Þ": "TH", "ø": "o", "Ø": "O", "đ": "d"}
)


def fold(s):
    s = unicodedata.normalize("NFKC", s).translate(SPECIAL)
    s = "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))
    return "".join(c for c in s.casefold() if c.isalnum())


def plain(s):  # accents off, special letters spelled out
    s = s.translate(SPECIAL)
    return "".join(c for c in unicodedata.normalize("NFKD", s) if not unicodedata.combining(c))


def tokens(name):
    return [fold(t) for t in re.split(r"[\s'\-.]+", name) if len(fold(t)) >= 4]


V = []  # (category, kind, text, secrets, title_too)


def add(cat, kind, text, secrets=(), title=True):
    V.append((cat, kind, text, [fold(s) for s in secrets if fold(s)], title))


FW = {c: chr(ord(c) + 0xFEE0) for c in "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz"}
CTX = ["Thank {n} for the order.", "Ask {n} about it.", "{n} signed it off.", "Cc {n} on the reply."]
for _ni, name in enumerate(NAMES):
    sec = tokens(name)
    first, *rest = name.split(" ", 1)
    restn = rest[0] if rest else ""
    alt = "".join(c.upper() if i % 2 else c.lower() for i, c in enumerate(name))
    forms = [
        name,
        name.lower(),
        name.upper(),
        alt,
        unicodedata.normalize("NFD", name),
        unicodedata.normalize("NFD", name.upper()),
        plain(name),
        plain(name).upper(),
        "".join(FW.get(c, c) for c in name),
    ]
    for sep in [" ", " ", " ", " ", "　", "\t", "  ", "\n", "\r\n", "\n    ", "", ".", "_", "-", " \n ", " "]:
        forms.append(first + sep + restn)
    forms += [
        first[:2] + "​" + first[2:] + " " + restn,
        first[:3] + "‍" + first[3:] + " " + restn,
        first + "⁠ " + restn,
        first[:3] + "­" + first[3:] + " " + restn,
        first + " " + restn[:2] + "﻿" + restn[2:],
    ]
    if "-" in name:
        for h in ["‐", "‑", "‒", "–", "—", "―", "−", "­", "﹣", "－", " ", "-\n", "", " - "]:
            forms.append(name.replace("-", h))
    if "'" in name:
        for a in ["’", "‘", "ʼ", "`", "´", "＇", "", " "]:
            forms.append(name.replace("'", a))
    if "K." in name:
        forms += [name.replace("K.", "K"), name.replace("K. ", "K.\n"), name.replace(" K. ", " K. ")]
    for i, f in enumerate(forms):
        add("name", "name-stated", CTX[i % len(CTX)].format(n=f), sec)
    for f in [
        name + "'s",
        "**" + name + "**",
        "(" + name + ")",
        '"' + name + '"',
        "#" + name.replace(" ", ""),
        "@" + plain(name).lower().replace(" ", "."),
    ]:
        add("name", "name-stated", f"See {f} today.", sec)
    add("name", "name-stated", name, sec)  # the whole message
    # glued to an underscore or a digit outside the name
    snake = plain(name).lower().replace(" ", "_").replace("'", "").replace("-", "_").replace(".", "")
    camel = plain(name).replace(" ", "").replace("'", "").replace("-", "").replace(".", "")
    for g in [
        f"invoice_{snake}.pdf",
        f"{snake}_2026.docx",
        f"@{camel}2",
        f"{camel}1990",
        f"IMG_{snake}",
        f"photo_{camel}",
    ]:
        add("name", "name-glued", f"Send {g} today.", sec)
    # forms the README does not claim
    for f in [
        first + "·" + restn,
        first + "+" + restn,
        first + "/" + restn,
        name.replace("'", "′"),
        name.replace("a", "а", 1),
        restn,
        first[0] + ". " + restn,
    ]:
        add("name", "name-unstated", f"Thank {f} for the order.", sec)
add("name", "name-unstated", "Thank Aasvelde Thrymvold for the order.", tokens("Asvelde Thrymvold"))
add("name", "name-unstated", "Thank Eulavine Broegsted-Vane for the order.", tokens("Eulavine Broegsted Vane"))
add("name", "name-unstated", "Thank Nuevelle Ostrakass for the order.", tokens("Nuevelle Ostrakass"))

# ---------------------------------------------------------------- best effort, stated forms
for e in [
    "q.velsthwaite+orders@example.com",
    "ORDERS@EXAMPLE.CO.UK",
    "o'dwyll@example.com",
    "o’dwyll@example.com",
    "zoë.k@example.com",
    "a=b@example.com",
    "x/y@sub.example.org",
    "first_last@shop.example.com",
    "1234@example.com",
    "info@my-shop.example.com",
    "hello@london.example.com",
    "Info@Example.Com",
    "sales&hire@example.net",
    "jo@例え.example.com",
    "rosé.wine@cellar.example.com",
]:
    loc, dom = e.split("@")
    sec = [p for p in re.split(r"[.+=/&'’_]", loc) if len(fold(p)) >= 2] + [dom.split(".")[0]]
    for ctx in ["Write to {a} today.", "<{a}>", "mailto:{a}"]:
        add("email", "best-stated", ctx.format(a=e), sec)
for p in [
    "0113 496 0123",
    "0113-496-0123",
    "0113.496.0123",
    "(0113) 496 0123",
    "0113 4960123",
    "01134960123",
    "0161 496 0789",
    "029 2018 0456",
    "028 9649 6234",
    "07700 900 123",
    "07700-900-123",
    "07700.900.123",
    "07700900123",
    "077 0090 0123",
    "0 7700 900123",
    "07700 900123",
    "07700 – 900 123",
    "01632/960 123",
    "(01632) 960123",
    "+44 113 496 0123",
    "+44 (0) 113 496 0123",
    "+44-161-496-0789",
    "+447700900123",
    "0044 7700 900123",
    "0044-161-496-0789",
    "(020) 7946 0123",
    "020 7946 0123",
    "02079460123",
    "020-7946-0123",
    "03069 990123",
    "08081 570123",
    "0909 8790123",
    "(202) 555-0143",
    "202-555-0143",
    "+44 7700 900 123",
]:
    groups = [g for g in re.split(r"\D+", p) if len(g) >= 3]
    for ctx in ["Ring {p} today.", "tel:{p}"]:
        add("phone", "best-stated", ctx.format(p=p), groups)
for a in [
    "£7",
    "£7.50",
    "£1,250",
    "£1,250.99",
    "£ 40",
    "40 £",
    "40£",
    "€19,99",
    "19,99 €",
    "€1.299,00",
    "$12",
    "$12.99",
    "¥3000",
    "¥ 3,000",
    "£2k",
    "£2.5k",
    "£1.2m",
    "£3bn",
    "£5-£10",
    "£5 – £10",
    "£15–20",
    "£1 500",
    "1 500 €",
    "GBP 250",
    "gbp250",
    "USD 40",
    "EUR 1.200,50",
    "40 pounds",
    "40 quid",
    "15 dollars",
    "15 bucks",
    "20 euros",
    "1 euro",
    "99p",
    "12.50p",
    "75 pence",
    "50 cents",
    "2k quid",
    "£12/hour",
    "(£45)",
    "-£45",
    "250 GBP",
]:
    nums = [g for g in re.split(r"[^\d]+", a) if g]
    add("amount", "best-stated", f"The fee is {a} for now.", nums)
for pc in ["ZZ1 1ZZ", "ZZ11ZZ", "ZZ1  1ZZ", "ZZ1\t1ZZ", "ZY9 9ZY", "ZZ10 1ZZ", "ZZ1A 1ZZ", "Z9 9ZZ", "ZY99 9ZY"]:
    a, b = (pc.split() + [""])[:2] if re.search(r"\s", pc) else (pc[:-3], pc[-3:])
    for ctx in ["Post it to {c}.", "({c})", "{c}, thanks"]:
        add("postcode", "best-stated", ctx.format(c=pc), [a, b])
for st in [
    "7 Example Road",
    "7a Example Road",
    "7A Example Road",
    "12 Example Lane",
    "3 Old Example Mews",
    "21 Upper Example Parade",
    "9 Example Ct",
    "9 Example Rd",
    "9 Example Ave",
    "14-16 Example Yard",
    "14/2 Example Walk",
    "14 to 16 Example Rise",
    "3 St. Example Lane",
    "8 Example Lodge",
    "11 EXAMPLE STREET",
    "4 Élan Example Way",
    "2 Example Hill",
    "40 Example Green",
    "6 Example Square",
    "5 Example Terrace",
]:
    num = st.split()[0]
    add(
        "street",
        "best-stated",
        f"Deliver to {st} please.",
        [num + " " + st.split()[1], st.split()[-2] + st.split()[-1]],
    )
for u in [
    "https://shop.example.com/p?id=4",
    "http://example.org",
    "ftp://files.example.net/x",
    "www.example.co.uk",
    "WWW.EXAMPLE.COM",
    "HTTPS://Example.com/Menu",
    "example.london",
    "shop.example.store/sale",
    "booking.example.io",
    "example.co.uk/menu",
    "example.ie",
    "my-shop.example.de",
    "example.xyz?ref=1",
    "example.org.uk",
    "sub.example.app",
    "(www.example.com)",
    "<https://example.com>",
    "https://example.com.",
    "https://example.com/quorrina",
    "example.shop",
]:
    host = re.sub(r"^[a-z]+://|^www\.", "", u.strip("()<>.").lower(), flags=re.I).split("/")[0].split("?")[0]
    add(
        "url",
        "best-stated",
        f"See {u} for details.",
        [host.replace(".", "")] + (["quorrina"] if "quorrina" in u else []),
    )
# best effort, unstated (information)
for t, s in [
    ("Write to info at example dot com.", ["info"]),
    ("Ring 07700 900123 ext 4.", []),
    ("Ring 7700 900123.", ["900123"]),
    ("Post to zz1 1zz.", ["zz11zz"]),
    ("Deliver to Example Road 7.", ["exampleroad7"]),
    ("It is CHF 40.", ["40"]),
    ("See Example.com today.", ["examplecom"]),
    ("See example.studio today.", ["examplestudio"]),
    ("The fee is forty pounds.", ["forty"]),
    ("Deliver to 7 example road.", ["7example"]),
]:
    add("best", "best-unstated", t, s)

# ---------------------------------------------------------------- ordinary strings that must stay as written
KEEP = [
    "Use logger.info, not print.",
    "Read user.email from the form.",
    "Call console.info for status lines.",
    "Use $1 in the replacement, not \\1.",
    "Pass $2 as the second argument.",
    "Use req.app.locals for settings.",
    "Use 2 pounds of flour per batch.",
    "Weigh 1 pound of butter.",
    "Set gutters to 4p.",
    "Body text at 1p6 leading.",
    "Use 12pt type.",
    "Call it a 3 Bed Terrace, not a house.",
    "List it as a 2 Bed Mews.",
    "Book the 3 Mile Walk for Sunday.",
    "Lesson 4 Close Reading needs a recap.",
    "Session 3 Power Walk starts at six.",
    "Cite ISBN 0-306-40615-2 with hyphens.",
    "ISBN 978-0-306-40615-7 is the new one.",
    "Open 09:30–17:00.",
    "Book for 12/03/2026.",
    "Doors at 7.30pm.",
    "Ship v2.10.3 first.",
    "Use Python 3.12.",
    "Use the A4 2PP template.",
    "Price it at 3 for 2.",
    "Score 4/5 stars.",
    "Use 1.5 line spacing.",
    "Top 10 Places to Eat.",
    "Unit 3 Example Park.",
    "Sort code 20-00-00.",
    "Takes 3 to 5 days.",
    "Ages 5-10 welcome.",
    "Use the hashtag #Spring2026.",
    "npm i lodash@4.17.",
    "Email user@localhost in tests.",
    "Write 'Frobnic.NET' with capitals.",
    "Serves 4.",
    "Use 1080p for video.",
    "Gate 7 Example Park.",
    "Our 2 Day Drive tour sells out.",
    "Mention the 5 Star Lodge rating.",
    "Call 999 in an emergency.",
    "Room 12 Example Court.",
    "Use model.pt files.",
    "Chapter 3 Example Close.",
]
for k in KEEP:
    add("keep", "keep", k)
