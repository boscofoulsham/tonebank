"""Eighteenth freelancer export: Pennywhistle Copy (Rhosyn, a copywriter), 18 chats. Her own business heads 12 chat
titles ("Pennywhistle Copy newsletter"), and her sign-off is hers; two clients, Cobbleside Bikes (7 chats) and
Harbourlight Cheese (6), are named only inside the chats as the recipients ("to Cobbleside Bikes"). Her own rules are
the same for every client, with one client rule each. Written in round 16 BEFORE any round-16 code change.

Usage: python eighteenc_make.py OUTDIR   (writes OUTDIR/data-2026-12-24.zip)
"""

import sys

from fourteenth_make import build_convs, write

FILL = "Every line is checked twice before it goes to the client and we answer each message the same day. "

CHATS = [
    (
        "Pennywhistle Copy newsletter",
        "2026-02-02",
        "Newsletter, written as Pennywhistle Copy, to Cobbleside Bikes about the spring ride.",
        "Dear riders, our next-gen routes are here!! A trailblazing season. " + FILL * 3,
        "Less formal. Never use next-gen. Keep it under 90 words. Sign off Pip pip, Rhosyn. Say riders, not customers.",
        "Hi riders,\n\nThe spring routes are out.\n\nPip pip,\nRhosyn",
    ),
    (
        "Pennywhistle Copy product page",
        "2026-02-16",
        "Product page, written as Pennywhistle Copy, for Harbourlight Cheese.",
        "Dear sir, a trailblazing cheddar for your table. " + FILL * 3,
        "Say wedges, not blocks. Less formal. Never use trailblazing. Under 90 words.",
        "Hi,\n\nThe cheddar comes in wedges.",
    ),
    (
        "Pennywhistle Copy ride report",
        "2026-03-02",
        "Ride report, written as Pennywhistle Copy, to Cobbleside Bikes.",
        "Our customers loved the next-gen ride 🚲🚲🚲🚲. " + FILL,
        "Use at most 2 emojis. Say riders, not customers. Never say next-gen.",
        "Our riders loved the ride 🚲🚲.",
    ),
    (
        "Pennywhistle Copy sale email",
        "2026-03-16",
        "Sale email, written as Pennywhistle Copy, to Harbourlight Cheese.",
        "Dear all, a trailblazing sale on blocks 🧀🧀🧀. " + FILL * 3,
        "At most 2 emojis. Say wedges, not blocks. Never use trailblazing. Sign off Pip pip, Rhosyn.",
        "Hi all,\n\nThe sale on wedges starts Friday 🧀.\n\nPip pip,\nRhosyn",
    ),
    (
        "Pennywhistle Copy order email",
        "2026-04-06",
        "Order email, written as Pennywhistle Copy, to Cobbleside Bikes.",
        "Dear customer, your order is ready. " + FILL * 3,
        "Keep it under 90 words. British spelling. Less formal. Pip pip, Rhosyn as the sign-off.",
        "Hi,\n\nYour order is ready.\n\nPip pip,\nRhosyn",
    ),
    (
        "Pennywhistle Copy rates note",
        "2026-04-20",
        "Rates note for Pennywhistle Copy.",
        "My day rate is high and I do not discount. " + FILL,
        "Leave the day rate out for now.",
        "My rates are on request.",
    ),
    (
        "Pennywhistle Copy about page",
        "2026-05-04",
        "About page, written as Pennywhistle Copy, for Harbourlight Cheese.",
        "Harbourlight Cheese makes next-gen, trailblazing cheese. " + FILL * 3,
        "Keep it under 90 words. Less formal. British spelling. Never say trailblazing.",
        "Harbourlight Cheese makes cheese in wedges. The colour is gold.",
    ),
    (
        "Pennywhistle Copy caption",
        "2026-05-18",
        "Caption, written as Pennywhistle Copy, to Cobbleside Bikes.",
        "Fresh rides 🚲🚲🚲 for our customers.",
        "At most 2 emojis. Say riders, not customers. Never use next-gen.",
        "Fresh rides 🚲🚲 for our riders.",
    ),
    (
        "Pennywhistle Copy delivery note",
        "2026-06-01",
        "Delivery note, written as Pennywhistle Copy, to Harbourlight Cheese.",
        "Dear client, your blocks are on the way. " + FILL,
        "Change Tuesday to Wednesday. Say wedges, not blocks.",
        "Dear client, your wedges are on the way on Wednesday.",
    ),
    (
        "Pennywhistle Copy holiday notice",
        "2026-06-15",
        "Holiday notice, written as Pennywhistle Copy, to Cobbleside Bikes.",
        "Dear customers, we are closed in August. " + FILL * 3,
        "Pip pip, Rhosyn as the sign off. Say riders not customers. Under 90 words.",
        "Hi riders,\n\nWe are closed in August.\n\nPip pip,\nRhosyn",
    ),
    (
        "Pennywhistle Copy care guide",
        "2026-06-29",
        "Care guide, written as Pennywhistle Copy, to Harbourlight Cheese.",
        "Our trailblazing wax keeps your blocks fresh. " + FILL,
        "Never use trailblazing. Say wedges, not blocks. Less formal.",
        "Our wax keeps your wedges fresh.",
    ),
    (
        "Pennywhistle Copy trail page",
        "2026-07-13",
        "Trail page, written as Pennywhistle Copy, for Cobbleside Bikes.",
        "Next-gen trails for your big day 🚲🚲🚲. " + FILL,
        "Never use next-gen. At most 2 emojis. Less formal.",
        "Trails for your big day 🚲🚲.",
    ),
    (
        "Cobbleside Bikes loyalty card",
        "2026-08-10",
        "Loyalty card text, to Cobbleside Bikes.",
        "Dear customers, collect a stamp for every ride. " + FILL,
        "Say riders, not customers. Less formal.",
        "Hi riders, collect a stamp for every ride.",
    ),
    (
        "Harbourlight Cheese workshop post",
        "2026-08-24",
        "Workshop post, to Harbourlight Cheese.",
        "Join our workshop for a trailblazing day. " + FILL,
        "Never use trailblazing.",
        "Join our workshop day.",
    ),
    (
        "Pennywhistle Copy intro",
        "2026-09-07",
        "Intro text for Pennywhistle Copy.",
        "Pennywhistle Copy writes copy for shops and makers. " + FILL,
        "Less formal. British spelling.",
        "Pennywhistle Copy writes copy for shops and makers, with a light touch.",
    ),
    (
        "Pennywhistle Copy thank-you",
        "2026-09-21",
        "Short thank-you, written as Pennywhistle Copy.",
        "Thanks for being riders.",
        "Fine as is.",
        "Glad it works.",
    ),
    (
        "Quick gear question",
        "2026-03-26",
        "How often should a bike chain be oiled?",
        "About every 200 miles.",
        "thanks",
        "You are welcome.",
    ),
    (
        "Rind question",
        "2026-06-24",
        "Can you eat cheese rind?",
        "Most rinds are edible.",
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
]


def main(out):
    write(out, build_convs(CHATS, "y"), name="data-2026-12-24.zip")


if __name__ == "__main__":
    main(sys.argv[1])
