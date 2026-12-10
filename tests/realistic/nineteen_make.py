"""Nineteenth scoped export, one owner (Rhodri) with three businesses, 15 chats: Dunnock Candles (casual), Nettlecombe
Clockworks (formal, "Note from Nettlecombe Clockworks") and Ferrule Stationers. Unquoted idioms sit last in comma lists
("Never use fluffy, spiffy, nuts and bolts"): every draft contains the whole idiom. Written in round 17 BEFORE any
round-17 code change. See eighteen_make.py.

Usage: python nineteen_make.py OUTDIR   (writes OUTDIR/data-2026-12-25.zip)
"""

import sys

from fourteenth_make import build_convs, write

FILL = "Every order is checked twice before it goes out and we answer each message within the day. "

D = "Dunnock Candles"
N = "Nettlecombe Clockworks"
F = "Ferrule Stationers"

CHATS = [
    (
        f"{D} wax email",
        "2026-01-12",
        f"Wax email for {D}.",
        "Dear sir, fluffy wax and nuts and bolts talk. " + FILL * 3,
        "Less formal. Never use fluffy, spiffy, nuts and bolts. Sign off Warm glow, Rhodri. Keep it under 70 words.",
        "Hi,\n\nWax is in. Wicks too.\n\nWarm glow,\nRhodri",
    ),
    (
        f"{D} wick sale",
        "2026-01-26",
        f"Wick sale post for {D}.",
        "A spiffy wick sale, all the nuts and bolts. " + FILL * 3,
        "Never use spiffy, nuts and bolts. Warm glow, Rhodri as the sign-off. Under 70 words. British spelling.",
        "Wick sale on Friday. The colour range is wide.\n\nWarm glow,\nRhodri",
    ),
    (
        f"{D} scent update",
        "2026-02-09",
        f"Scent update for {D}.",
        "Dear sir, fluffy scents, and the bits and bobs. " + FILL * 3,
        "Less formal. Never use fluffy, dinky, bits and bobs. Sign off Warm glow, Rhodri.",
        "Hi,\n\nScents are in.\n\nWarm glow,\nRhodri",
    ),
    (
        f"{N} service note",
        "2026-02-16",
        f"Service note for {N}.",
        "Hey, the odds and ends are fixed, a snazzy service. " + FILL,
        "More formal. Never use snazzy, odds and ends. Yours faithfully, Rhodri Pell as the sign-off.",
        "Note from Nettlecombe Clockworks.\n\nYour clock is repaired.\n\nYours faithfully,\nRhodri Pell",
    ),
    (
        f"{N} parts list",
        "2026-03-02",
        f"Parts list for {N}.",
        "Hey, snazzy springs and all the odds and ends. " + FILL,
        "Make it more formal. Never use snazzy, jaunty, odds and ends. Yours faithfully, Rhodri Pell.",
        "Note from Nettlecombe Clockworks.\n\nThe parts are listed.\n\nYours faithfully,\nRhodri Pell",
    ),
    (
        f"{N} winding guide",
        "2026-03-09",
        f"Winding guide for {N}.",
        "Hey, jaunty winding tips, all the nuts and bolts. " + FILL,
        "More formal. Never use jaunty, nuts and bolts. Sign off Yours faithfully, Rhodri Pell.",
        "Note from Nettlecombe Clockworks.\n\nWinding is weekly.\n\nYours faithfully,\nRhodri Pell",
    ),
    (
        f"{F} pen email",
        "2026-03-16",
        f"Pen email for {F}.",
        "Dear sir, dinky pens and the odds and ends. " + FILL,
        "Never use dinky, odds and ends. Sign off Ink on, Rhodri. Less formal.",
        "Hi,\n\nPens are in.\n\nInk on,\nRhodri",
    ),
    (
        f"{F} notebook post",
        "2026-03-30",
        f"Notebook post for {F}.",
        "A dinky notebook, nuts and bolts for writers 📓📓📓. " + FILL,
        "Use at most 2 emojis. Never use dinky, nuts and bolts. Ink on, Rhodri as the sign-off.",
        "Notebooks are in 📓📓.\n\nInk on,\nRhodri",
    ),
    (
        "Quick knot question",
        "2026-04-09",
        "How do I tie a bowline?",
        "Make a loop, rabbit out of the hole.",
        "thanks",
        "You are welcome.",
    ),
    (
        "Wick question",
        "2026-04-12",
        "What is a wick trimmer?",
        "A small pair of scissors for wicks.",
        "thanks",
        "You are welcome.",
    ),
]


def main(out):
    write(out, build_convs(CHATS, "x"), name="data-2026-12-25.zip")


if __name__ == "__main__":
    main(sys.argv[1])
