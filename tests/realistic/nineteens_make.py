"""Nineteenth export, one potter: Marlpit Ceramics (Teodor), 38 chats Jan to Nov 2026, no scopes. Written in round 17
BEFORE any round-17 code change. Focus: take-backs that name an axis without a quoted word ("Sentence length is up to
you now", "I or we, either is fine now", "Formality is your call now", "Spelling doesn't matter now"); four bans whose
own phrase holds a release word ("over the moon", "back to basics", "off-the-shelf", "game over"); four bans
reaffirmed in new wordings ("Still steering clear of 'earthy', as before"); limits for emails and for posts, set
separately, one of them with the kind of writing in a leading clause. See eighteens_make.py.

Usage: python nineteens_make.py OUTDIR   (writes OUTDIR/data-2026-12-24.zip)
"""

import sys

from fourteenth_make import build_convs, write

FILL = "Every pot is fired twice and glazed by hand and we answer each message the same day. "
LONG = (
    "The kiln is open and the pots are glazed and the shelves are full and the staff are ready and the kettle is on. "
)

T = "Marlpit Ceramics"

# (day, title, correction, text the first draft should contain)
CHATS = [
    (
        "01-06",
        f"{T} welcome email",
        "Make it less formal. Keep each sentence under 16 words. Never say over the moon.",
        "We are over the moon to see you. " + LONG,
    ),
    (
        "01-20",
        f"{T} price email",
        "Less formal please. Sentences under 16 words. Never say back to basics.",
        "Dear sir, back to basics pricing. " + LONG,
    ),
    (
        "02-03",
        f"{T} class email",
        "Make it less formal. Never say off-the-shelf. No emojis.",
        "Dear sir, off-the-shelf mugs 🍵🍵. " + FILL,
    ),
    (
        "02-17",
        f"{T} stockist email",
        "Never say game over. No emojis. Write in the first person singular, I not we.",
        "Game over for dull shelves 🍵. " + FILL,
    ),
    (
        "03-03",
        f"{T} repair email",
        "Dont say over the moon. Write as I, not we. Use British spelling.",
        "We are over the moon with the colour. " + FILL,
    ),
    (
        "03-17",
        f"{T} invoice email",
        "Never use back to basics. Use British spelling. Sign off Steady hands, Teodor.",
        "Back to basics colour. Best, Teodor. " + FILL,
    ),
    (
        "04-07",
        f"{T} kiln email",
        "Never say off-the-shelf. Steady hands, Teodor as the sign-off. No exclamation marks.",
        "An off-the-shelf kiln!! Best, Teodor. " + FILL,
    ),
    (
        "04-21",
        f"{T} shipping email",
        "Never say game over. No exclamation marks. Under 100 words.",
        "Game over for slow post!! " + FILL * 7,
    ),
    (
        "05-05",
        f"{T} glaze email",
        "Keep emails under 100 words. Sign off Steady hands, Teodor.",
        "The glaze list. Best, Teodor. " + FILL * 7,
    ),
    (
        "05-19",
        f"{T} market email",
        "Keep emails under 100 words. Never use earthy.",
        "An earthy market day. " + FILL * 7,
    ),
    (
        "06-02",
        f"{T} Snapboard post",
        "On Snapboard posts, use at most 3 emojis. Never use earthy.",
        "Earthy mugs 🍵🍵🍵🍵🍵 #clay #mug #glaze #kiln #pots #craft. ",
    ),
    (
        "06-16",
        f"{T} Chatterwall post",
        "At most 3 emojis on social posts. Use at most 3 hashtags. Never use artisan.",
        "Artisan mugs 🍵🍵🍵🍵🍵 #clay #mug #glaze #kiln #pots. ",
    ),
    (
        "06-30",
        f"{T} caption",
        "For Snapboard captions, keep it under 40 words. Never use artisan. Use at most 3 hashtags.",
        "Artisan glaze day. " + FILL * 3 + "#clay #mug #glaze #kiln #pots. ",
    ),
    (
        "07-14",
        f"{T} Chatterwall caption",
        "Captions on social posts should be under 40 words. Never use bespoke. Use at most 3 hashtags.",
        "Bespoke glaze day. " + FILL * 3 + "#clay #mug #glaze #kiln #pots. ",
    ),
    (
        "07-28",
        f"{T} newsletter",
        "Never use bespoke. Never use curated. Make it less formal.",
        "A bespoke, curated shelf. Dear all, " + LONG,
    ),
    (
        "08-11",
        f"{T} gallery email",
        "Never use curated. Use the Oxford comma.",
        "A curated show of mugs, bowls and plates. " + FILL,
    ),
    ("08-25", f"{T} sentence take-back", "Sentence length is up to you now.", ""),
    ("09-01", f"{T} person take-back", "I or we, either is fine now.", ""),
    ("09-08", f"{T} formality take-back", "Formality is your call now.", ""),
    ("09-15", f"{T} spelling take-back", "Spelling doesn't matter now.", ""),
    ("09-22", f"{T} bang take-back", "Exclamation marks are up to you now.", ""),
    ("09-29", f"{T} hashtag take-back", "Hashtag count doesn't matter now.", ""),
    ("10-13", f"{T} earthy check", "Still steering clear of 'earthy', as before.", "Earthy glaze. "),
    ("10-20", f"{T} artisan check", "'Artisan' remains banned.", "Artisan glaze. "),
    ("10-27", f"{T} bespoke check", "My position on 'bespoke' hasn't changed: leave it out.", "Bespoke glaze. "),
    ("11-03", f"{T} curated check", "I'm not lifting the 'curated' ban.", "Curated glaze. "),
    ("11-10", f"{T} formal single", "Make it a bit more formal.", "Hi there, the glaze list. "),
    ("11-17", f"{T} over the moon again", "Don't say over the moon.", "We are over the moon. "),
    ("11-24", f"{T} one-off", "Use 'we' on this one, it's a joint statement.", "I am writing. "),
]

REPLIES = [
    "Hello Sam,\n\nThanks for your order. It ships on Friday.\n\nSteady hands,\nTeodor",
    "Hello Sam,\n\nYour mug is packed. The glaze is bright.\n\nSteady hands,\nTeodor",
    "Hello Ana,\n\nThe class is on the 9th. Bring an apron.\n\nSteady hands,\nTeodor",
]


def chats():
    out = []
    for n, (day, title, corr, extra) in enumerate(CHATS):
        d1 = "Hello Sam, thanks so much for your order!! " + extra
        if not extra:
            d1 = "Hello Sam, thanks so much for your order. " + FILL
        out.append((title, f"2026-{day}", f"Draft a short message for {T}: {title.lower()}.", d1, corr, REPLIES[n % 3]))
    return out


def main(out):
    write(out, build_convs(chats(), "w"), name="data-2026-12-24.zip")


if __name__ == "__main__":
    main(sys.argv[1])
