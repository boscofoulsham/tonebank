"""Seventeenth export, one potter: Thornwick Pottery (Isolde), 42 chats Jan to Nov 2026, no scopes. Written in round 15
BEFORE any round-15 code change. Standing changes (sign-off "Warmly" to "Kiln-fresh", "Hello" to "Hiya", "I" to "we"),
changes said in two later chats (120 to 80 words, no exclamation marks to at most one), a single newer mention (American
spelling), flip-flops (formality), twelve rules taken back in wordings the README did not list ("The ban on 'earthy' is
over", "'artisanal' doesn't bother me any more", "Hashtags are no problem any more", ...), one ban that is repeated
beside an unrelated "fine, thanks", and one-offs given with a reason ("Use 'I' here, it's a personal note to my
sister", "No sign-off on this one, it's going out as a text"). See seventeenth_make.py.

Usage: python seventeenths_make.py OUTDIR   (writes OUTDIR/data-2026-12-20.zip)
"""

import sys

from fourteenth_make import build_convs, write

FILL = "Every piece is checked twice before it leaves the kiln and we answer each message the same day. "

# (date, title, correction, extra words the first draft should contain)
CHATS = [
    ("01-06", "Thornwick Pottery booking email", "Sign off Warmly, Isolde.", ""),
    ("01-20", "Thornwick Pottery price reply", "Open with Hello. Keep it under 120 words.", ""),
    ("02-03", "Thornwick Pottery gift note", "I, not we. Never use world-class.", "A world-class gift. "),
    (
        "02-17",
        "Thornwick Pottery class email",
        "Warmly, Isolde as the sign-off. No exclamation marks. Sentences under 18 words.",
        "",
    ),
    ("03-03", "Thornwick Pottery glaze post", "Open with Hello. Never use earthy.", "An earthy glaze. "),
    ("03-17", "Thornwick Pottery shop update", "Keep it under 120 words. Never use artisanal.", "Artisanal mugs. "),
    (
        "03-31",
        "Thornwick Pottery mug listing",
        "Use I, not we. Never use top-notch. Never use handmade. More formal.",
        "Top-notch, handmade mugs. ",
    ),
    (
        "04-14",
        "Thornwick Pottery delivery email",
        "Sign off Warmly, Isolde. Under 120 words. Never use handmade.",
        "Handmade bowls. ",
    ),
    (
        "04-28",
        "Thornwick Pottery workshop post",
        "I, not we. Never use earthy. Never use stunning.",
        "Earthy, stunning vases. ",
    ),
    (
        "05-12",
        "Thornwick Pottery wedding enquiry",
        "No exclamation marks. Never use world-class. Never use curated.",
        "A curated, world-class set. ",
    ),
    (
        "05-26",
        "Thornwick Pottery stockist email",
        "Never use artisanal. Never use authentic. Less formal.",
        "An authentic, artisanal range. ",
    ),
    (
        "06-09",
        "Thornwick Pottery Snapboard",
        "Use at most 2 hashtags. Never use timeless. British spelling.",
        "Timeless forms #clay #glaze #kiln #mug #studio ",
    ),
    (
        "06-23",
        "Thornwick Pottery caption",
        "Never use stunning. Never use cosy. Keep posts under 40 words. Use at most 1 emoji.",
        "A stunning, cosy bowl 🏺🏺🏺 ",
    ),
    (
        "07-07",
        "Thornwick Pottery caption two",
        "Use at most 2 hashtags. Never use curated. More formal. Never use dreamy.",
        "A dreamy, curated shelf #pots #clay #shelf #light ",
    ),
    (
        "07-21",
        "Thornwick Pottery order email",
        "Never use top-notch. Never use authentic. Never use rustic.",
        "Top-notch, authentic, rustic jugs. ",
    ),
    (
        "08-04",
        "Thornwick Pottery newsletter",
        "Never use timeless. Never use cosy. Use at most 1 emoji. British spelling please.",
        "A timeless, cosy autumn 🏺🏺 ",
    ),
    (
        "08-18",
        "Thornwick Pottery greeting email",
        "From now on open with Hiya, not Hello. Keep posts under 40 words.",
        "Hello Sam, ",
    ),
    ("09-01", "Thornwick Pottery team page", "It's we from now on, not I. Never use dreamy.", "I make dreamy bowls. "),
    (
        "09-15",
        "Thornwick Pottery sign-off email",
        "Going forward, sign off with Kiln-fresh, Isolde. Never use rustic.",
        "A rustic jug. Warmly, Isolde ",
    ),
    (
        "09-29",
        "Thornwick Pottery thank-you",
        "Keep it under 80 words. Never use world-class.",
        "A world-class thank you. ",
    ),
    (
        "10-06",
        "Thornwick Pottery launch email",
        "Use at most one exclamation mark. Less formal.",
        "Hiya Sam, the new range is out!! ",
    ),
    (
        "10-13",
        "Thornwick Pottery note to Mum",
        "Use 'I' here, it's a personal note to my sister.",
        "We hope you are well. ",
    ),
    ("10-20", "Thornwick Pottery order status", "Sentences under 18 words. Keep it under 80 words.", ""),
    (
        "10-27",
        "Thornwick Pottery text message",
        "No sign-off on this one, it's going out as a text. Skip the greeting here, it's a sticky note on the studio door.",
        "Hiya Sam, Kiln-fresh, Isolde ",
    ),
    ("11-03", "Thornwick Pottery earthy glaze", "The ban on 'earthy' is over.", ""),
    ("11-04", "Thornwick Pottery artisanal range", "'artisanal' doesn't bother me any more.", ""),
    ("11-05", "Thornwick Pottery handmade range", "You're allowed to say 'handmade' now.", ""),
    ("11-06", "Thornwick Pottery stunning vases", "'stunning' is back on the menu.", ""),
    ("11-07", "Thornwick Pottery curated shelf", "I've made my peace with 'curated'.", ""),
    ("11-08", "Thornwick Pottery authentic clay", "No need to avoid 'authentic' any more.", ""),
    ("11-09", "Thornwick Pottery timeless forms", "Forget what I said about 'timeless'.", ""),
    ("11-10", "Thornwick Pottery cosy mugs", "I'm over the 'cosy' thing.", ""),
    ("11-11", "Thornwick Pottery dreamy glaze", "You can say dreamy now.", ""),
    ("11-12", "Thornwick Pottery rustic jugs", "Rustic is no longer banned.", ""),
    ("11-13", "Thornwick Pottery hashtags", "Hashtags are no problem any more.", ""),
    ("11-14", "Thornwick Pottery emojis", "I don't mind emojis any more.", ""),
    ("11-15", "Thornwick Pottery post length", "Forget the word limit on posts from now on.", ""),
    ("11-16", "Thornwick Pottery exclamation", "Use at most one exclamation mark.", "Hiya Sam, the kiln is open!! "),
    ("11-17", "Thornwick Pottery US order", "Use American spelling.", "The colour of the glaze is blue. "),
    ("11-18", "Thornwick Pottery world-class", "Still no 'world-class', I mean it.", "A world-class finish. "),
    ("11-19", "Thornwick Pottery bespoke one", "Never use bespoke. Fine, thanks.", "A bespoke order. "),
    ("11-20", "Thornwick Pottery bespoke two", "Never use bespoke.", "A bespoke tile. "),
]

LONGISH = ("120 words", "40 words", "80 words", "18 words")

REPLIES = [
    "Hi Sam,\n\nThanks for your order. It ships on Friday.",
    "Hiya Sam,\n\nYour order is packed. The glaze is a deep blue.",
    "Hiya Ana,\n\nThe workshop is on the 9th. Bring an apron.",
]


def chats():
    out = []
    for n, (day, title, corr, extra) in enumerate(CHATS):
        long_draft = any(k in corr for k in LONGISH)
        d1 = "Hello Sam, thanks so much for your order!! " + extra + (FILL * 7 if long_draft else FILL)
        d2 = REPLIES[n % len(REPLIES)]
        out.append(
            (title, f"2026-{day}", f"Draft a short message for Thornwick Pottery: {title.lower()}.", d1, corr, d2)
        )
    return out


def main(out):
    write(out, build_convs(chats(), "u"), name="data-2026-12-20.zip")


if __name__ == "__main__":
    main(sys.argv[1])
