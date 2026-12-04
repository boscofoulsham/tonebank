"""Sixteenth freelancer export: Hartwell Words (Odette, a copywriter), 20 chats, no business scopes of her own to
split by. Two clients are named inside her chats: Brindle Hotel (7 chats) and Skerry Brewing (4). Her own rules are
the same for every client, apart from one client rule (Brindle: guests, not customers). Her sign-off is
"Thanks, Odette" in every client's chats. One banned phrase ("tucked away") is banned in chats for both clients,
and one accepted draft of a client uses it before the ban, followed by a one-off. Written in round 14 BEFORE any
round-14 code change. See sixteenth_make.py.

Usage: python sixteenthc_make.py OUTDIR   (writes OUTDIR/data-2026-12-18.zip)
"""

import sys

from fourteenth_make import build_convs, write

FILL = "Every line is checked twice before it goes to the client and we answer each message the same day. "

CHATS = [
    (
        "Brindle Hotel welcome email",
        "2026-02-02",
        "Welcome email for Brindle Hotel guests, for Hartwell Words.",
        "Dear valued customers, welcome to Brindle Hotel!! A tucked away gem. " + FILL * 3,
        "British spelling. No exclamation marks. Never say tucked away. Sign off Thanks, Odette. Say guests, not customers.",
        "Dear guests,\n\nWelcome to Brindle Hotel. The colour of the rooms is calm.\n\nThanks,\nOdette",
    ),
    (
        "Brindle Hotel spa page",
        "2026-02-16",
        "Spa page for Brindle Hotel.",
        "Our customers love the spa, a tucked away retreat!! " + FILL * 2,
        "Say guests, not customers. Never say tucked away. No exclamation marks. Keep each sentence under 22 words.",
        "Our guests love the spa. It is a quiet retreat on the first floor.",
    ),
    (
        "Skerry Brewing launch post",
        "2026-03-02",
        "Launch post for Skerry Brewing.",
        "Skerry Brewing has a bold new ale!! " + FILL * 2,
        "British spelling. No exclamation marks. Sign off Thanks, Odette.",
        "Skerry Brewing has a new ale. The colour is deep amber.\n\nThanks,\nOdette",
    ),
    (
        "Brindle Hotel menu copy",
        "2026-03-16",
        "Menu copy for Brindle Hotel.",
        "Dear all, the menu is tucked away on page two. " + FILL,
        "Keep each sentence under 22 words. Sign off Thanks, Odette.",
        "Dear all,\n\nThe menu is on page two.\n\nThanks,\nOdette",
    ),
    (
        "Hartwell Words about page",
        "2026-04-06",
        "About page for Hartwell Words.",
        "Hartwell Words writes copy for hotels and breweries. " + FILL,
        "Make it less formal. British spelling.",
        "Hartwell Words writes copy for hotels and breweries, with a light touch.",
    ),
    (
        "Skerry Brewing taproom sign",
        "2026-04-20",
        "Taproom sign copy for Skerry Brewing.",
        "Skerry Brewing taproom, a tucked away spot by the river.",
        "Never say tucked away. Less formal please.",
        "Skerry Brewing taproom, by the river.",
    ),
    (
        "Brindle Hotel river view",
        "2026-05-04",
        "Room description for the river view suite at Brindle Hotel.",
        "Tucked away by the river, the suite faces the water.",
        "For this one only, use one exclamation mark.",
        "Tucked away by the river, the suite faces the water!",
    ),
    (
        "Brindle Hotel events page",
        "2026-05-18",
        "Events page for Brindle Hotel.",
        "Dear customers, our events are the best. " + FILL * 2,
        "No exclamation marks. Say guests, not customers. Sign off Thanks, Odette.",
        "Dear guests,\n\nOur events are held in the garden room.\n\nThanks,\nOdette",
    ),
    (
        "Skerry Brewing newsletter",
        "2026-06-01",
        "Newsletter for Skerry Brewing.",
        "Skerry Brewing brings you a new pale ale! " + FILL * 2,
        "Keep each sentence under 22 words. British spelling. Less formal.",
        "Skerry Brewing brings you a new pale ale. The colour is light gold.",
    ),
    (
        "Brindle Hotel offer email",
        "2026-06-15",
        "Offer email for Brindle Hotel.",
        "Dear customers, enjoy 10 percent off!! " + FILL * 2,
        "No exclamation marks. Thanks, Odette as the sign off.",
        "Dear guests,\n\nEnjoy 10 percent off this month.\n\nThanks,\nOdette",
    ),
    (
        "Skerry Brewing event post",
        "2026-06-29",
        "Event post for Skerry Brewing.",
        "Skerry Brewing tasting night is on Friday!! " + FILL,
        "No exclamation marks. Sign off Thanks, Odette.",
        "Skerry Brewing tasting night is on Friday.\n\nThanks,\nOdette",
    ),
    (
        "Hartwell Words rate card",
        "2026-07-13",
        "Rate card intro for Hartwell Words.",
        "Hartwell Words charges by the day. " + FILL,
        "Keep each sentence under 22 words.",
        "Hartwell Words charges by the day.",
    ),
    (
        "Brindle Hotel wedding page",
        "2026-07-27",
        "Wedding page for Brindle Hotel.",
        "Brindle Hotel hosts weddings for customers who want a quiet day. " + FILL,
        "Say guests, not customers. British spelling.",
        "Brindle Hotel hosts weddings for guests who want a quiet day.",
    ),
    (
        "Skerry Brewing about page",
        "2026-08-10",
        "About page for Skerry Brewing.",
        "Skerry Brewing is a family brewery. " + FILL,
        "Never say tucked away. Less formal.",
        "Skerry Brewing is a family brewery on the river.",
    ),
    (
        "Brindle Hotel christmas email",
        "2026-08-24",
        "Christmas email for Brindle Hotel.",
        "Dear customers, Christmas is coming. " + FILL,
        "Make it less formal. Sign off Thanks, Odette.",
        "Hi guests,\n\nChristmas is coming.\n\nThanks,\nOdette",
    ),
    (
        "Hartwell Words invoice",
        "2026-09-07",
        "Invoice note for Hartwell Words.",
        "The invoice is attached. " + FILL,
        "That is fine, thanks.",
        "The invoice is attached.",
    ),
    (
        "Colour question",
        "2026-03-25",
        "What is a good colour for a hotel brochure cover?",
        "Deep green works well.",
        "thanks",
        "You are welcome.",
    ),
    (
        "Brewing question",
        "2026-06-24",
        "How long does a pale ale ferment?",
        "About two weeks.",
        "thanks",
        "You are welcome.",
    ),
    (
        "Flapjack recipe",
        "2026-08-12",
        "Easy flapjack recipe",
        "Melt 150g butter with 100g syrup and stir in 250g oats, bake 20 minutes.",
        "how long does it keep?",
        "A week in a tin.",
    ),
    (
        "Hartwell Words website tagline",
        "2026-09-21",
        "Tagline for the Hartwell Words website.",
        "Words that work for you.",
        "Keep each sentence under 22 words. No exclamation marks.",
        "Words that work for you.",
    ),
]


def main(out):
    write(out, build_convs(CHATS, "c"), name="data-2026-12-18.zip")


if __name__ == "__main__":
    main(sys.argv[1])
