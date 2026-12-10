"""Eighteenth scoped export, one owner (Gwen) with three businesses, 15 chats: Kittiwake Chandlery (casual), Olwen Vane
Tailoring (formal, "Reply from Olwen Vane Tailoring", a name that reads as a person) and Bramblecott Honey. Two idioms
are banned unquoted in two businesses each ("dont say hustle and bustle", "never say tried and tested"): every draft
contains the whole idiom. Written in round 16 BEFORE any round-16 code change. See seventeenth_make.py.

Usage: python eighteen_make.py OUTDIR   (writes OUTDIR/data-2026-12-23.zip)
"""

import sys

from fourteenth_make import build_convs, write

FILL = "Every order is checked twice before it goes out and we answer each message within the day. "

K = "Kittiwake Chandlery"
O = "Olwen Vane Tailoring"  # noqa: E741
B = "Bramblecott Honey"

CHATS = [
    (
        f"{K} mooring email",
        "2026-01-12",
        f"Mooring email for {K}.",
        "Dear sir, the hustle and bustle of the quay is seafaring at its best. " + FILL * 3,
        "Less formal. Dont say hustle and bustle. Sign off Fair winds, Gwen. Keep it under 70 words.",
        "Hi,\n\nThe quay is busy. Mooring is open.\n\nFair winds,\nGwen",
    ),
    (
        f"{K} rope sale",
        "2026-01-26",
        f"Rope sale post for {K}.",
        "A seafaring rope sale amid the hustle and bustle. " + FILL * 3,
        "Never use seafaring. Fair winds, Gwen as the sign-off. Under 70 words. British spelling.",
        "Rope sale on Friday. The colour range is wide.\n\nFair winds,\nGwen",
    ),
    (
        f"{K} chart update",
        "2026-02-09",
        f"Chart update for {K}.",
        "Dear sir, our seafaring charts are updated. The hustle and bustle of the season. " + FILL * 3,
        "Never say hustle and bustle. Never use seafaring. Keep it under 70 words.",
        "New charts are in.",
    ),
    (
        f"{K} sail repair",
        "2026-02-23",
        f"Sail repair reply for {K}.",
        "Dear sir, we repair sails. Regards, the team. " + FILL * 3,
        "Less formal. Sign off Fair winds, Gwen. British spelling please.",
        "Hi,\n\nWe repair sails.\n\nFair winds,\nGwen",
    ),
    (
        f"Reply from {O} about a suit",
        "2026-01-15",
        f"Reply from {O} to a customer about a suit.",
        "Hey! A tried and tested cut, off-the-peg quality. " + FILL * 3,
        "More formal. Never say tried and tested. Never use off-the-peg. No emojis. Sign off Kind regards, Gwen.",
        "Dear Mr Hale,\n\nYour suit is ready for a fitting.\n\nKind regards,\nGwen",
    ),
    (
        f"Reply from {O} about alterations",
        "2026-01-29",
        f"Reply from {O} about alterations.",
        "Hi! Our tried and tested alterations 😀😀. " + FILL * 3,
        "More formal. Dont say tried and tested. No emojis. Kind regards, Gwen as the sign off.",
        "Dear Ms Reed,\n\nYour alterations are in hand.\n\nKind regards,\nGwen",
    ),
    (
        f"Reply from {O} about a wedding",
        "2026-02-12",
        f"Reply from {O} to a groom.",
        "Hey! An off-the-peg wedding suit 😀. " + FILL * 3,
        "More formal. Never use off-the-peg. No emojis.",
        "Dear Mr Lyle,\n\nYour wedding suit is in hand.",
    ),
    (
        f"Reply from {O} about fabric",
        "2026-02-26",
        f"Reply from {O} about fabric.",
        "Hey! Tried and tested wool. Cheers, Gwen " + FILL * 3,
        "Never say tried and tested. More formal. Sign off Kind regards, Gwen.",
        "Dear Ms Orme,\n\nThe wool has arrived.\n\nKind regards,\nGwen",
    ),
    (
        f"{B} jar label",
        "2026-01-19",
        f"Jar label text for {B}.",
        "Our sticky tried and tested honey. " + FILL * 3,
        "Never use sticky. Never say tried and tested. Use at most 2 emojis. Sign off Sweetly, Gwen.",
        "Pure honey from our own hives.\n\nSweetly,\nGwen",
    ),
    (
        f"{B} market post",
        "2026-02-02",
        f"Market post for {B}.",
        "Sticky honey amid the hustle and bustle of the market 🍯🍯🍯🍯. " + FILL,
        "Dont say hustle and bustle. Never use sticky. At most 2 emojis.",
        "Honey at the market 🍯🍯.",
    ),
    (
        f"{B} newsletter",
        "2026-02-16",
        f"Newsletter for {B}.",
        "Dear customers, the hustle and bustle of spring 🍯🍯🍯. " + FILL,
        "Use at most 2 emojis. Never say hustle and bustle. Sweetly, Gwen as the sign-off.",
        "Spring is here 🍯🍯.\n\nSweetly,\nGwen",
    ),
    (
        f"{B} gift box",
        "2026-03-02",
        f"Gift box text for {B}.",
        "A sticky, tried and tested gift. " + FILL,
        "Never use sticky. Never say tried and tested. Sign off Sweetly, Gwen.",
        "A gift box of honey.\n\nSweetly,\nGwen",
    ),
    (
        "Quick knot question",
        "2026-03-09",
        "How do I tie a bowline?",
        "Make a loop, rabbit out of the hole.",
        "thanks",
        "You are welcome.",
    ),
    (
        "Hem question",
        "2026-03-12",
        "What is a blind hem?",
        "A hem with nearly invisible stitches.",
        "thanks",
        "You are welcome.",
    ),
    (
        "Honey recipe",
        "2026-03-14",
        "Easy honey cake recipe",
        "Mix 200g honey with 100g butter and 250g flour, bake 40 minutes.",
        "how long does it keep?",
        "A week in a tin.",
    ),
]


def main(out):
    write(out, build_convs(CHATS, "x"), name="data-2026-12-23.zip")


if __name__ == "__main__":
    main(sys.argv[1])
