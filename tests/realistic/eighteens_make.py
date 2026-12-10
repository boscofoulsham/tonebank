"""Eighteenth export, one lantern maker: Quillfeather Lanterns (Odalys), 31 chats Jan to Nov 2026, no scopes. Written in
round 16 BEFORE any round-16 code change. Six bans, an emoji ban, a no-exclamation rule, a hashtag cap and a word limit
are each taken back in August to October in plain everyday wordings ("I've warmed to 'gleaming' actually", "The
hand-poured rule can go", "Emojis are welcome now", "The word limit can go"); three rules are reaffirmed in later
sentences that use release-like words ("Still no 'twinkly', that hasn't changed"); standing changes, one value said
once, and two one-offs with a reason. See eighteen_make.py.

Usage: python eighteens_make.py OUTDIR   (writes OUTDIR/data-2026-12-22.zip)
"""

import sys

from fourteenth_make import build_convs, write

FILL = "Every lantern is wired and tested twice before it leaves the bench and we answer each message the same day. "

# (date, title, correction, extra words the first draft should contain)
CHATS = [
    (
        "01-07",
        "Quillfeather Lanterns welcome email",
        "Open with Evening. Sign off Best, Odalys. Never use gleaming.",
        "A gleaming brass lantern. ",
    ),
    (
        "01-21",
        "Quillfeather Lanterns price reply",
        "Never use luminous. Never use hand-poured. No emojis.",
        "Luminous, hand-poured wax 🕯️🕯️. ",
    ),
    (
        "02-04",
        "Quillfeather Lanterns gift note",
        "Never use gleaming. Never use radiant. No exclamation marks.",
        "A gleaming, radiant gift!! ",
    ),
    (
        "02-18",
        "Quillfeather Lanterns class email",
        "Never use luminous. Never use exquisite. Keep it under 90 words.",
        "Exquisite, luminous glass. " + FILL * 6,
    ),
    (
        "03-04",
        "Quillfeather Lanterns glass post",
        "Never use hand-poured. Never use glowing. Use at most 3 hashtags.",
        "Hand-poured, glowing glass #glass #lamp #wax #light #craft ",
    ),
    (
        "03-18",
        "Quillfeather Lanterns shop update",
        "Never use radiant. Never use twinkly. No emojis. Keep it under 90 words.",
        "Radiant, twinkly strings 🌟🌟. " + FILL * 6,
    ),
    (
        "04-01",
        "Quillfeather Lanterns stockist email",
        "Never use exquisite. Never use dazzling. No exclamation marks.",
        "Exquisite, dazzling shades!! ",
    ),
    (
        "04-15",
        "Quillfeather Lanterns Snapboard",
        "Never use glowing. Never use twinkly. Use at most 3 hashtags.",
        "Glowing, twinkly windows #lamp #glass #night #warm #shop ",
    ),
    (
        "04-29",
        "Quillfeather Lanterns order email",
        "Never use dazzling. Sentences under 20 words. Keep it under 90 words.",
        "A dazzling order. " + FILL * 6,
    ),
    (
        "05-13",
        "Quillfeather Lanterns delivery email",
        "Sentences under 20 words. No emojis. Best, Odalys as the sign-off.",
        "Your lantern is on its way 🕯️🕯️. " + FILL,
    ),
    (
        "05-27",
        "Quillfeather Lanterns repair email",
        "From now on sign off with Glow on, Odalys. Never use ethereal.",
        "An ethereal repair. Best, Odalys ",
    ),
    (
        "06-10",
        "Quillfeather Lanterns thank-you",
        "Never use gleaming. Glow on, Odalys as the sign-off.",
        "A gleaming thank you. Best, Odalys ",
    ),
    (
        "06-24",
        "Quillfeather Lanterns booking email",
        "Going forward, open with Hello, not Evening.",
        "Evening Sam, thanks for booking. ",
    ),
    (
        "07-08",
        "Quillfeather Lanterns launch email",
        "No exclamation marks. Never use luminous.",
        "A luminous launch!! ",
    ),
    (
        "07-22",
        "Quillfeather Lanterns sentence email",
        "Sentences under 20 words. Make it more formal.",
        "The shop is open and the lanterns are lit and the glass is warm and the staff are ready and the kettle is on. ",
    ),
    ("08-05", "Quillfeather Lanterns gleaming brass", "I've warmed to 'gleaming' actually, go for it.", ""),
    ("08-12", "Quillfeather Lanterns luminous glass", "Luminous? Fine by me, from here on.", ""),
    ("08-19", "Quillfeather Lanterns hand-poured wax", "The hand-poured rule can go.", ""),
    ("08-26", "Quillfeather Lanterns radiant shades", "Radiant has grown on me, it can stay.", ""),
    ("09-02", "Quillfeather Lanterns exquisite lamps", "Bring back 'exquisite'.", ""),
    ("09-09", "Quillfeather Lanterns glowing windows", "Use 'glowing' whenever you like.", ""),
    ("09-16", "Quillfeather Lanterns emoji post", "Emojis are welcome now, as many as suit the post.", ""),
    ("09-23", "Quillfeather Lanterns bang post", "Exclamation marks are back in.", ""),
    ("09-30", "Quillfeather Lanterns hashtag post", "The hashtag cap can go.", ""),
    ("10-07", "Quillfeather Lanterns long post", "The word limit can go.", ""),
    ("10-14", "Quillfeather Lanterns twinkly check", "Still no 'twinkly', that hasn't changed.", "Twinkly lights. "),
    ("10-21", "Quillfeather Lanterns dazzling check", "Never say dazzling, not now and not ever.", "Dazzling glass. "),
    (
        "10-28",
        "Quillfeather Lanterns sentence check",
        "Sentences under 20 words, same as ever.",
        "The shop is open and the lanterns are lit and the glass is warm and the staff are ready and the kettle is on. ",
    ),
    (
        "11-04",
        "Quillfeather Lanterns card insert",
        "No sign-off here, it's going on a card insert.",
        "Hello Sam, Glow on, Odalys ",
    ),
    (
        "11-11",
        "Quillfeather Lanterns party invite",
        "Use as many emojis as you like on this one, it's a party invite.",
        "Hello Sam, you are invited. ",
    ),
    ("11-18", "Quillfeather Lanterns twinkly again", "Never use twinkly.", "Twinkly lights. "),
]

REPLIES = [
    "Hello Sam,\n\nThanks for your order. It ships on Friday.\n\nGlow on,\nOdalys",
    "Hello Sam,\n\nYour order is packed. The glass is clear.\n\nGlow on,\nOdalys",
    "Hello Ana,\n\nThe class is on the 9th. Bring an apron.\n\nGlow on,\nOdalys",
]


def chats():
    out = []
    for n, (day, title, corr, extra) in enumerate(CHATS):
        d1 = "Evening Sam, thanks so much for your order!! " + extra + FILL
        out.append(
            (
                title,
                f"2026-{day}",
                f"Draft a short message for Quillfeather Lanterns: {title.lower()}.",
                d1,
                corr,
                REPLIES[n % 3],
            )
        )
    return out


def main(out):
    write(out, build_convs(chats(), "w"), name="data-2026-12-22.zip")


if __name__ == "__main__":
    main(sys.argv[1])
