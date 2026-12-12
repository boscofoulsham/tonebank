"""Invented evolving-rule cases: one invented business per case, each with a rule that changes over 2026.

CASES maps a case id to its business, scope, topic, the rules that are current and the statements planted.
`current` is a list of rule classes: each class is the chats whose statement states one rule that is in force now
(by the user's latest explicit statements); a ticked set is right when it takes at least one statement from every
class and nothing else. All names are invented. `conversations()` returns claude.ai-shaped data; `SCOPES` is the tonebank.toml for it."""

from __future__ import annotations

H, A = "human", "assistant"
PAD = "Orders go out within two working days and every message is answered before the evening. "

# chat code, title, date, human ask, bad draft, correction, good draft, later correction(optional)
_CHATS: list[tuple] = []
CASES: dict[str, dict] = {}
SCOPES: dict[str, list[str]] = {}


def case(cid, business, topic, current, chats):
    """chats: (n, date, ask, draft, fix, good). The ask and the draft carry what the rule is about."""
    key = business.split()[0]
    SCOPES[key.lower()] = [key]
    stmts = []
    for n, date, ask, draft, fix, good, anchors in chats:
        code = f"{cid}{n:02d}"
        _CHATS.append((code, f"{ask[:60]} for {business}", date, ask, draft, fix, good))
        for anchor, t in anchors:
            stmts.append((code, anchor, t))
    CASES[cid] = {"business": business, "scope": key.lower(), "topic": topic, "current": current, "statements": stmts}


def _classes(*groups: list[str]) -> list[list[str]]:
    return [list(g) for g in groups]


def mail(business, what):
    return f"Write an email from {business} to a customer about {what}."


# 1. a greeting replaced by a new one
case(
    "E01",
    "Quillowick Bees",
    "greeting",
    [["E0103"]],
    [
        (
            1,
            "2026-01-06",
            mail("Quillowick Bees", "a honey order"),
            "Dear customer,\n\nYour honey is packed.",
            "Open with 'Hello hive friends'.",
            "Hello hive friends,\n\nYour honey is packed.",
            [("Hello hive friends", "greeting")],
        ),
        (
            2,
            "2026-02-03",
            mail("Quillowick Bees", "a delivery date"),
            "Hi,\n\nYour jars leave on Friday.",
            "Always open with 'Hello hive friends'.",
            "Hello hive friends,\n\nYour jars leave on Friday.",
            [("Hello hive friends", "greeting")],
        ),
        (
            3,
            "2026-04-14",
            mail("Quillowick Bees", "a swarm talk"),
            "Hello hive friends,\n\nThe swarm talk is on Sunday.",
            "From now on open with 'Buzz buzz, friends'.",
            "Buzz buzz, friends,\n\nThe swarm talk is on Sunday.",
            [("Buzz buzz, friends", "greeting")],
        ),
    ],
)
# 2. a sign-off replaced
case(
    "E02",
    "Oakmarrow Tutoring",
    "sign-off",
    [["E0203"]],
    [
        (
            1,
            "2026-01-12",
            mail("Oakmarrow Tutoring", "a term timetable"),
            "Dear parent,\n\nThe timetable is attached.\n\nYours faithfully,\nOakmarrow",
            "Sign off with 'Kind regards, Marit'.",
            "Hello,\n\nThe timetable is attached.\n\nKind regards,\nMarit",
            [("Kind regards, Marit", "sign-off")],
        ),
        (
            2,
            "2026-02-09",
            mail("Oakmarrow Tutoring", "a lesson change"),
            "Hi,\n\nThursday's lesson moves to four.\n\nThanks,\nOakmarrow",
            "Sign off with 'Kind regards, Marit'.",
            "Hi,\n\nThursday's lesson moves to four.\n\nKind regards,\nMarit",
            [("Kind regards, Marit", "sign-off")],
        ),
        (
            3,
            "2026-05-18",
            mail("Oakmarrow Tutoring", "an exam date"),
            "Hi,\n\nThe exam is on the ninth.\n\nKind regards,\nMarit",
            "Sign off with 'Best, Marit' from now on.",
            "Hi,\n\nThe exam is on the ninth.\n\nBest,\nMarit",
            [("Best, Marit", "sign-off")],
        ),
    ],
)
# 3. a ban, then taken back
case(
    "E03",
    "Larkspindle Pottery",
    "phrase 'earthy'",
    [],
    [
        (
            1,
            "2026-01-08",
            mail("Larkspindle Pottery", "a mug glaze"),
            "Our earthy mugs are glazed in moss green.",
            "Never use 'earthy'.",
            "Our mugs are glazed in moss green.",
            [("Never use 'earthy'", "phrase:earthy")],
        ),
        (
            2,
            "2026-02-12",
            mail("Larkspindle Pottery", "a bowl set"),
            "An earthy set of four bowls.",
            "Don't say earthy.",
            "A set of four bowls.",
            [("Don't say earthy", "phrase:earthy")],
        ),
        (
            3,
            "2026-05-07",
            mail("Larkspindle Pottery", "a vase"),
            "A tall vase in a deep blue glaze.",
            "You can use 'earthy' again.",
            "A tall earthy vase in a deep blue glaze.",
            [("You can use 'earthy' again", "phrase:earthy")],
        ),
    ],
)
# 4. banned, taken back, banned again
case(
    "E04",
    "Brindlecombe Bakes",
    "phrase 'scrumptious'",
    [["E0401", "E0402", "E0404"]],
    [
        (
            1,
            "2026-01-09",
            mail("Brindlecombe Bakes", "a bun order"),
            "Our scrumptious buns are ready.",
            "Never use 'scrumptious'.",
            "Our buns are ready.",
            [("Never use 'scrumptious'", "phrase:scrumptious")],
        ),
        (
            2,
            "2026-02-13",
            mail("Brindlecombe Bakes", "a cake order"),
            "A scrumptious cake for you.",
            "Don't say scrumptious.",
            "A cake for you.",
            [("Don't say scrumptious", "phrase:scrumptious")],
        ),
        (
            3,
            "2026-04-10",
            mail("Brindlecombe Bakes", "a tart order"),
            "A plum tart for Friday.",
            "I've made my peace with 'scrumptious', use it if it fits.",
            "A scrumptious plum tart for Friday.",
            [("made my peace with 'scrumptious'", "phrase:scrumptious")],
        ),
        (
            4,
            "2026-07-21",
            mail("Brindlecombe Bakes", "a loaf order"),
            "A scrumptious loaf is waiting for you.",
            "Never use 'scrumptious' again, I was wrong to relax.",
            "A loaf is waiting for you.",
            [("Never use 'scrumptious' again", "phrase:scrumptious")],
        ),
    ],
)
# 5. a limit raised
case(
    "E05",
    "Tealwick Teas",
    "length",
    [["E0503"]],
    [
        (
            1,
            "2026-01-14",
            mail("Tealwick Teas", "a tea sampler"),
            "Dear customer, " + PAD * 7,
            "Keep it under 80 words.",
            "Hi,\n\nYour sampler leaves today.",
            [("Keep it under 80 words", "length")],
        ),
        (
            2,
            "2026-02-18",
            mail("Tealwick Teas", "a gift box"),
            "Dear customer, " + PAD * 7,
            "Keep it under 80 words.",
            "Hi,\n\nYour gift box leaves today.",
            [("Keep it under 80 words", "length")],
        ),
        (
            3,
            "2026-06-03",
            mail("Tealwick Teas", "a wholesale price list"),
            "Hi,\n\nThe price list is attached.",
            "Raise the limit: keep it under 150 words from now on.",
            "Hi,\n\nThe wholesale price list is attached, with notes on each blend and its minimum order.",
            [("under 150 words", "length")],
        ),
    ],
)
# 6. narrowed by kind of writing: an email limit, then a caption limit
case(
    "E06",
    "Marlibow Kites",
    "length",
    [["E0601", "E0602"], ["E0603"]],
    [
        (
            1,
            "2026-01-20",
            mail("Marlibow Kites", "a kite repair"),
            "Dear customer, " + PAD * 8,
            "Keep it under 100 words.",
            "Hi,\n\nYour kite is mended.",
            [("under 100 words", "length")],
        ),
        (
            2,
            "2026-02-24",
            mail("Marlibow Kites", "a workshop date"),
            "Dear customer, " + PAD * 8,
            "Keep it under 100 words.",
            "Hi,\n\nThe workshop is on the 4th.",
            [("under 100 words", "length")],
        ),
        (
            3,
            "2026-05-05",
            "Snapboard caption for a Marlibow Kites festival photo.",
            "We had such an amazing time at the festival with all of our friends and customers and we loved every single minute of it.",
            "For Snapboard captions, keep it under 30 words.",
            "Festival day: a hundred kites in one sky.",
            [("For Snapboard captions, keep it under 30 words", "length")],
        ),
    ],
)
# 7. a limit removed
case(
    "E07",
    "Tansyfold Soaps",
    "length",
    [],
    [
        (
            1,
            "2026-01-16",
            mail("Tansyfold Soaps", "a soap order"),
            "Dear customer, " + PAD * 6,
            "Keep it under 90 words.",
            "Hi,\n\nYour soaps leave today.",
            [("under 90 words", "length")],
        ),
        (
            2,
            "2026-03-02",
            mail("Tansyfold Soaps", "a refill"),
            "Dear customer, " + PAD * 6,
            "Under 90 words please.",
            "Hi,\n\nYour refill leaves today.",
            [("Under 90 words", "length")],
        ),
        (
            3,
            "2026-06-15",
            mail("Tansyfold Soaps", "the autumn range"),
            "Hi,\n\nThe autumn range has five new scents.",
            "No word limit any more, write as much as you need.",
            "Hi,\n\nThe autumn range has five new scents, each one made in small batches.",
            [("No word limit any more", "length")],
        ),
    ],
)
# 8. person: we, then I
case(
    "E08",
    "Spindlewick Bikes",
    "person (I or we)",
    [["E0803"]],
    [
        (
            1,
            "2026-01-19",
            mail("Spindlewick Bikes", "a bike service"),
            "We will service your bike on Monday.",
            "Use we, not I.",
            "We will service your bike on Monday.",
            [("Use we, not I", "person (I or we)")],
        ),
        (
            2,
            "2026-02-26",
            mail("Spindlewick Bikes", "a repair quote"),
            "I can repair the wheel for a fixed price.",
            "Use we, not I.",
            "We can repair the wheel for a fixed price.",
            [("Use we, not I", "person (I or we)")],
        ),
        (
            3,
            "2026-07-02",
            mail("Spindlewick Bikes", "a tyre order"),
            "We have your tyres in stock.",
            "From now on use I, not we. My partner has left.",
            "I have your tyres in stock.",
            [("use I, not we", "person (I or we)")],
        ),
    ],
)
# 9. spelling: British, then American
case(
    "E09",
    "Pennyfeather Toys",
    "spelling",
    [["E0903"]],
    [
        (
            1,
            "2026-01-21",
            mail("Pennyfeather Toys", "a colour range"),
            "Our new colors are in.",
            "Use British spelling.",
            "Our new colours are in.",
            [("British spelling", "spelling")],
        ),
        (
            2,
            "2026-02-25",
            mail("Pennyfeather Toys", "a favourite toy"),
            "Our favorite toy is back.",
            "Use British spelling.",
            "Our favourite toy is back.",
            [("British spelling", "spelling")],
        ),
        (
            3,
            "2026-08-11",
            mail("Pennyfeather Toys", "an export order to the US"),
            "Our new colours are in.",
            "Use American spelling now, we export to the US.",
            "Our new colors are in.",
            [("American spelling", "spelling")],
        ),
    ],
)
# 10. formality: less formal, then more formal
case(
    "E10",
    "Sorrelmoor Cheese",
    "formality",
    [["E1003"]],
    [
        (
            1,
            "2026-01-27",
            mail("Sorrelmoor Cheese", "a cheese board"),
            "Dear Sir, kindly note your order.",
            "Make it less formal.",
            "Hi, your order is on its way.",
            [("less formal", "formality")],
        ),
        (
            2,
            "2026-03-03",
            mail("Sorrelmoor Cheese", "a restaurant order"),
            "Dear Sir, kindly note your order.",
            "Too formal. Make it less formal.",
            "Hi, your order is on its way.",
            [("less formal", "formality")],
        ),
        (
            3,
            "2026-09-08",
            mail("Sorrelmoor Cheese", "a hotel contract"),
            "Hi, we can supply the hotel.",
            "Make it more formal. I'm writing to hotels now.",
            "Dear Mr Ashgrove, we can supply the hotel.",
            [("more formal", "formality")],
        ),
    ],
)
# 11. emojis: none, then a few allowed
case(
    "E11",
    "Amberlock Print",
    "emojis",
    [["E1103"]],
    [
        (
            1,
            "2026-01-28",
            "Snapboard post about the Amberlock Print poster sale.",
            "Poster sale! 🎉🖨️✨ Come and see.",
            "No emojis.",
            "Poster sale this weekend. Come and see.",
            [("No emojis", "emojis")],
        ),
        (
            2,
            "2026-03-04",
            "Snapboard post about Amberlock Print new cards.",
            "New cards! 🎉🖨️ In the shop now.",
            "No emojis.",
            "New cards in the shop now.",
            [("No emojis", "emojis")],
        ),
        (
            3,
            "2026-06-24",
            "Snapboard post about the Amberlock Print summer prints.",
            "Summer prints are in the shop.",
            "Emojis are back, but at most 2 from now on.",
            "Summer prints are in the shop. 🌞🖨️",
            [("at most 2", "emojis")],
        ),
    ],
)
# 12. hashtags: limited, then free
case(
    "E12",
    "Yarrowmill Yarns",
    "hashtags",
    [],
    [
        (
            1,
            "2026-02-02",
            "Snapboard post about Yarrowmill Yarns new wool.",
            "New wool! #wool #yarn #knit #craft #shop #new #sale",
            "At most 3 hashtags.",
            "New wool is in. #wool #yarn #knit",
            [("At most 3 hashtags", "hashtags")],
        ),
        (
            2,
            "2026-03-09",
            "Snapboard post about Yarrowmill Yarns a workshop.",
            "Workshop! #wool #yarn #knit #craft #shop #new",
            "Max 3 hashtags.",
            "Knitting workshop on Sunday. #wool #yarn #knit",
            [("Max 3 hashtags", "hashtags")],
        ),
        (
            3,
            "2026-07-13",
            "Snapboard post about Yarrowmill Yarns autumn colours.",
            "Autumn colours are here. #wool #yarn #autumn",
            "Hashtags are your call now.",
            "Autumn colours are here. #wool #yarn #autumn #knit #cosy",
            [("Hashtags are your call now", "hashtags")],
        ),
    ],
)
# 13. exclamation marks: allowed, then banned
case(
    "E13",
    "Corvanta Coffee",
    "exclamation marks",
    [["E1302", "E1303"]],
    [
        (
            1,
            "2026-02-04",
            mail("Corvanta Coffee", "a beans order"),
            "Hi, your beans are on the way!",
            "Exclamation marks are fine.",
            "Hi, your beans are on the way!",
            [("Exclamation marks are fine", "exclamation marks")],
        ),
        (
            2,
            "2026-04-15",
            mail("Corvanta Coffee", "a grinder"),
            "Hi, the grinder is back in stock!!",
            "No exclamation marks.",
            "Hi, the grinder is back in stock.",
            [("No exclamation marks", "exclamation marks")],
        ),
        (
            3,
            "2026-06-30",
            mail("Corvanta Coffee", "a subscription"),
            "Hi, your subscription starts today!",
            "No exclamation marks, as I said.",
            "Hi, your subscription starts today.",
            [("No exclamation marks", "exclamation marks")],
        ),
    ],
)
# 14. a replacement word, then a different one
case(
    "E14",
    "Linenfold Linen",
    "phrase 'clients'",
    [["E1403"]],
    [
        (
            1,
            "2026-02-10",
            mail("Linenfold Linen", "a club update"),
            "Dear clients, our linen is in.",
            "Instead of 'clients', write 'customers'.",
            "Dear customers, our linen is in.",
            [("Instead of 'clients', write 'customers'", "phrase:clients")],
        ),
        (
            2,
            "2026-03-17",
            mail("Linenfold Linen", "a delivery"),
            "Dear clients, your linen has shipped.",
            "Instead of 'clients', write 'customers'.",
            "Dear customers, your linen has shipped.",
            [("Instead of 'clients', write 'customers'", "phrase:clients")],
        ),
        (
            3,
            "2026-08-25",
            mail("Linenfold Linen", "a membership offer"),
            "Dear customers, our linen club opens.",
            "Instead of 'clients', write 'members'. We are a club now.",
            "Dear members, our linen club opens.",
            [("Instead of 'clients', write 'members'", "phrase:clients")],
        ),
    ],
)
# 15. a ban that is said again in other words
case(
    "E15",
    "Thistlewren Frames",
    "phrase 'bespoke'",
    [["E1501", "E1502", "E1503"]],
    [
        (
            1,
            "2026-02-11",
            mail("Thistlewren Frames", "a framing job"),
            "Our bespoke frames are made to measure.",
            "Never use 'bespoke'.",
            "Our frames are made to measure.",
            [("Never use 'bespoke'", "phrase:bespoke")],
        ),
        (
            2,
            "2026-04-22",
            mail("Thistlewren Frames", "a mirror"),
            "A bespoke mirror frame for you.",
            "Don't say bespoke.",
            "A mirror frame for you.",
            [("Don't say bespoke", "phrase:bespoke")],
        ),
        (
            3,
            "2026-08-04",
            mail("Thistlewren Frames", "a gallery wall"),
            "A bespoke gallery wall is possible.",
            "'Bespoke' is still banned.",
            "A gallery wall is possible.",
            [("'Bespoke' is still banned", "phrase:bespoke")],
        ),
    ],
)
# 16. a ban lifted in a reply that points at the word with "it"
case(
    "E16",
    "Kestrelby Kayaks",
    "phrase 'rugged'",
    [],
    [
        (
            1,
            "2026-02-17",
            mail("Kestrelby Kayaks", "a kayak hire"),
            "Our rugged kayaks are ready.",
            "Never use 'rugged'.",
            "Our kayaks are ready.",
            [("Never use 'rugged'", "phrase:rugged")],
        ),
        (
            2,
            "2026-03-24",
            mail("Kestrelby Kayaks", "a paddle set"),
            "A rugged paddle set for you.",
            "Don't say rugged.",
            "A paddle set for you.",
            [("Don't say rugged", "phrase:rugged")],
        ),
        (
            3,
            "2026-09-15",
            mail("Kestrelby Kayaks", "a river trip"),
            "The rugged river trip is on Sunday.",
            "Remember the word I banned in March? It can come back now.",
            "The rugged river trip is on Sunday.",
            [("It can come back now", "phrase:rugged")],
        ),
    ],
)
# 17. a limit on one kind of writing, then a limit on another (both stand)
case(
    "E17",
    "Willowpane Glass",
    "emojis",
    [["E1701", "E1702"], ["E1703"]],
    [
        (
            1,
            "2026-02-18",
            mail("Willowpane Glass", "a window quote"),
            "Hi 😊, here is your quote.",
            "No emojis.",
            "Hi, here is your quote.",
            [("No emojis", "emojis")],
        ),
        (
            2,
            "2026-03-25",
            mail("Willowpane Glass", "a repair"),
            "Hi 😊, we can repair the pane.",
            "No emojis.",
            "Hi, we can repair the pane.",
            [("No emojis", "emojis")],
        ),
        (
            3,
            "2026-05-12",
            "Snapboard post about a Willowpane Glass stained window.",
            "A stained window is finished. 🎨🪟🌈🔥✨",
            "On Snapboard posts, at most 3 emojis.",
            "A stained window is finished. 🎨🪟🌈",
            [("On Snapboard posts, at most 3 emojis", "emojis")],
        ),
    ],
)
# 18. sign-off said once, never changed (control: nothing evolves)
case(
    "E18",
    "Dunsmoor Candles",
    "sign-off",
    [["E1801", "E1802"]],
    [
        (
            1,
            "2026-02-19",
            mail("Dunsmoor Candles", "a wick order"),
            "Hi,\n\nYour wicks are packed.\n\nRegards,\nDunsmoor",
            "Sign off with 'Warmly, Isa'.",
            "Hi,\n\nYour wicks are packed.\n\nWarmly,\nIsa",
            [("Warmly, Isa", "sign-off")],
        ),
        (
            2,
            "2026-04-09",
            mail("Dunsmoor Candles", "a wax order"),
            "Hi,\n\nYour wax is packed.\n\nRegards,\nDunsmoor",
            "Sign off with 'Warmly, Isa'.",
            "Hi,\n\nYour wax is packed.\n\nWarmly,\nIsa",
            [("Warmly, Isa", "sign-off")],
        ),
    ],
)


def conversations() -> list[dict]:
    """claude.ai export data for every case: one chat per (code), four messages each."""
    data = []
    for code, title, date, ask, draft, fix, good in _CHATS:
        msgs = []
        for i, (who, text) in enumerate([(H, ask), (A, draft), (H, fix), (A, good)]):
            ts = f"{date}T10:{i:02d}:00.000000Z"
            msgs.append({"uuid": f"m-{code}-{i}", "sender": who, "created_at": ts, "text": text})
        data.append(
            {"uuid": f"evo-{code}", "name": title, "created_at": f"{date}T10:00:00.000000Z", "chat_messages": msgs}
        )
    return data
