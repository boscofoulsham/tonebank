"""Seventeenth export, two separate businesses of one owner (Greta) that share two clients: Pennock Press (formal; prints
for schools and lodges) and Saltmarsh Kayaks (casual; tours and team days). Shared clients: Elmwood Primary (one Pennock
chat, two Saltmarsh chats) and Greywater Lodge (two Pennock chats, one Saltmarsh chat). Each chat names its own business
("Reply from Saltmarsh Kayaks ...", "for Pennock Press"). The businesses' sign-offs and formality contradict each other.
Written in round 15 BEFORE any round-15 code change. See seventeenth_make.py.

Usage: python seventeenthd_make.py OUTDIR   (writes OUTDIR/data-2026-12-22.zip)
"""

import sys

from fourteenth_make import build_convs, write

FILL = "Every job is checked twice before it goes out and we answer each message within the day. "

CHATS = [
    (
        "Pennock Press: Elmwood Primary prospectus",
        "2026-02-02",
        "Prospectus copy for Elmwood Primary, for Pennock Press.",
        "Hey! A tasteful, bargain prospectus. Let's touch base soon. " + FILL * 3,
        "More formal. Sign off With thanks, Greta. Never use tasteful. Never say touch base.",
        "Dear Headteacher,\n\nThe prospectus is attached.\n\nWith thanks,\nGreta",
    ),
    (
        "Reply from Saltmarsh Kayaks: Elmwood Primary trip",
        "2026-02-09",
        "Reply from Saltmarsh Kayaks to Elmwood Primary about a trip.",
        "Dear Sir, an epic day on the water. Let's touch base. " + FILL * 3,
        "Less formal. Never use epic. Never say touch base. Sign off Paddle on, Greta.",
        "Hi there,\n\nThe trip is booked.\n\nPaddle on,\nGreta",
    ),
    (
        "Pennock Press: Greywater Lodge menu cards",
        "2026-02-23",
        "Menu cards for Greywater Lodge, for Pennock Press.",
        "A bargain set of tasteful cards. " + FILL * 3,
        "British spelling. Never use bargain. Under 140 words.",
        "The cards use a deep green. The colour is rich.",
    ),
    (
        "Saltmarsh Kayaks: Greywater Lodge team day",
        "2026-03-02",
        "Team day email for Greywater Lodge, for Saltmarsh Kayaks.",
        "Dear team, a thrill-seeker day with an epic finish 🛶🛶🛶🛶. " + FILL,
        "Less formal. At most 2 emojis. Never use thrill-seeker. Paddle on, Greta as the sign-off.",
        "Hi team,\n\nThe day is booked 🛶🛶.\n\nPaddle on,\nGreta",
    ),
    (
        "Pennock Press: invoice reminder",
        "2026-03-16",
        "Invoice reminder from Pennock Press.",
        "Hi, quick reminder about the invoice. " + FILL * 4,
        "Much more formal. Under 140 words. Never use bargain.",
        "Dear Sir,\n\nThis is a reminder about the attached invoice.",
    ),
    (
        "Reply from Saltmarsh Kayaks: summer rates",
        "2026-03-30",
        "Reply from Saltmarsh Kayaks about summer rates.",
        "Dear Madam, a thrill-seeker deal 🛶🛶🛶. " + FILL * 2,
        "Be less formal. British spelling. Never use thrill-seeker. At most 2 emojis.",
        "Hi,\n\nThe summer rates start in June. The colour of the boats is red 🛶🛶.",
    ),
    (
        "Pennock Press: Greywater Lodge brochure",
        "2026-04-13",
        "Brochure for Greywater Lodge, for Pennock Press.",
        "Hey, a tasteful brochure. Let's touch base. " + FILL * 3,
        "More formal. Never say touch base. Never use tasteful. With thanks, Greta as the sign off.",
        "Dear Sir,\n\nThe brochure is attached.\n\nWith thanks,\nGreta",
    ),
    (
        "Saltmarsh Kayaks: Elmwood Primary kit list",
        "2026-04-27",
        "Kit list for Elmwood Primary, for Saltmarsh Kayaks.",
        "Dear all, an epic kit list. " + FILL * 2,
        "Never use epic. Less formal. Sign off Paddle on, Greta.",
        "Hi all,\n\nThe kit list is below.\n\nPaddle on,\nGreta",
    ),
    (
        "Pennock Press: wedding stationery",
        "2026-05-11",
        "Wedding stationery copy from Pennock Press.",
        "A bargain bundle of cards. " + FILL * 3,
        "British spelling please. Keep it under 140 words. More formal.",
        "Dear couple,\n\nThe stationery is in ivory. The colour is soft.",
    ),
    (
        "Saltmarsh Kayaks: weekend tours",
        "2026-05-25",
        "Weekend tour post for Saltmarsh Kayaks.",
        "Join our epic weekend tours 🛶🛶🛶🛶!",
        "At most 2 emojis. Never say epic. British spelling.",
        "Join our weekend tours 🛶🛶!",
    ),
    (
        "Pennock Press: trade price list",
        "2026-06-08",
        "Trade price list from Pennock Press.",
        "Hi, a bargain list. Let's touch base. " + FILL,
        "Never use bargain. Never say touch base.",
        "Dear Sir,\n\nThe trade price list is attached.",
    ),
    (
        "Reply from Saltmarsh Kayaks: Elmwood Primary refund",
        "2026-06-22",
        "Reply from Saltmarsh Kayaks about a refund for Elmwood Primary.",
        "Dear Sir, we will refund the deposit. Let's touch base. " + FILL,
        "Less formal. Sign off Paddle on, Greta. Never say touch base.",
        "Hi,\n\nWe will refund the deposit.\n\nPaddle on,\nGreta",
    ),
    (
        "Newsletter ideas",
        "2026-04-02",
        "Give me three ideas for a newsletter.",
        "Seasonal tips, customer stories and a competition.",
        "thanks",
        "You are welcome.",
    ),
    (
        "Tide table question",
        "2026-06-15",
        "How do I read a tide table?",
        "Look for the high and low times and the heights.",
        "thanks",
        "You are welcome.",
    ),
]


def main(out):
    write(out, build_convs(CHATS, "w"), name="data-2026-12-22.zip")


if __name__ == "__main__":
    main(sys.argv[1])
