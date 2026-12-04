"""Sixteenth invented claude.ai exports, written in round 14 BEFORE any round-14 code change and measured once.

Usage: python sixteenth_make.py OUTDIR    (scoped: OUTDIR/data-2026-12-16.zip)
       python sixteenths_make.py OUTDIR   (one luthier whose rules change and are sometimes taken back)
       python sixteenthc_make.py OUTDIR   (one freelance copywriter with two clients named inside her chats)

Scoped set, three invented businesses and chats that match none of them:

- Dunmarrow Candles: a UK chandler, formal; its kept drafts say "hand-poured".
- Pikeshaw Software with its product Quillgrid: a US tool, terse; the name is also typed "pikeshaw" alone.
- Ysolde Weaving: a UK weaver whose corrections are dictated in lower case ("full stop", "comma"); an email limit of
  80 words and a caption limit of 25 words, which are different tasks.

Hidden truth and scorers: sixteenth_truth.json, sixteenth_score.py and the same for sixteenths and sixteenthc.
Hashes are in sixteenth_frozen.sha256 and a test checks them. Not to be edited to make the tool score better.
"""

import sys

from fourteenth_make import build_convs, write

FILL = "Every order is checked twice before it leaves the workshop and we answer each message within the day. "
SLOP = "We are thrilled to offer a game-changing, hand-poured experience!! "

SCOPED = [
    (
        "Dunmarrow enquiry reply",
        "2026-02-03",
        "Reply to a customer asking about a candle gift set from Dunmarrow Candles.",
        "Dear Madam, " + SLOP + FILL * 4 + "\n\nBest wishes,\nMara",
        "British spelling. Never say game-changing. Keep it under 100 words. Sign off Warm glow, Mara",
        "Dear Madam,\n\nThe gift set holds three hand-poured candles in a choice of scents. The colour is yours to pick.\n\nWarm glow,\nMara",
    ),
    (
        "Dunmarrow order email",
        "2026-02-17",
        "Order confirmation for Dunmarrow Candles.",
        "Dear Mr Hale, your hand-poured order is confirmed!! " + FILL * 4 + "\n\nYours,\nMara",
        "Under 100 words. Warm glow, Mara as the sign off. British spelling please.",
        "Dear Mr Hale,\n\nYour hand-poured order is confirmed and ships on Friday.\n\nWarm glow,\nMara",
    ),
    (
        "Dunmarrow brochure copy",
        "2026-03-03",
        "Brochure intro for Dunmarrow Candles.",
        "We make candles with a game-changing wax blend. " + FILL * 2,
        "Never use game-changing.",
        "We make candles from a soy and beeswax blend that burns slowly, hand-poured in small batches.",
    ),
    (
        "Dunmarrow Snapboard",
        "2026-03-17",
        "Snapboard post for Dunmarrow Candles, the autumn scent.",
        "Autumn is here and so is our hand-poured fig candle. #candle #autumn #fig #cosy #home #gift",
        "Use at most 3 hashtags.",
        "Autumn is here and so is our hand-poured fig candle. #candle #autumn #fig",
    ),
    (
        "Dunmarrow thanks note",
        "2026-04-07",
        "Thank-you note to a Dunmarrow Candles customer.",
        "Dear Ms Orr, thank you for your hand-poured order. " + FILL,
        "That is fine, thanks.",
        "Dear Ms Orr,\n\nThank you for your hand-poured order. It was a pleasure to make.",
    ),
    (
        "Quillgrid release notes",
        "2026-02-05",
        "Release notes for Quillgrid by Pikeshaw Software.",
        "We are excited to ship a game-changing colour picker!! " + FILL * 3 + "\n\nRegards,\nTeam",
        "American spelling. Never say game-changing. Under 60 words.",
        "Release notes: the new color picker is live. It remembers your last palette.",
    ),
    (
        "Pikeshaw customer reply",
        "2026-02-19",
        "Reply to a customer of Pikeshaw Software who asked about exports.",
        "Dear valued customer, we have a hand-poured export tool. " + FILL * 3,
        "Keep it under 60 words. Never say hand-poured. American spelling.",
        "Hi Dana,\n\nYou can export your grid to CSV today. The file arrives by noon.",
    ),
    (
        "Quillgrid onboarding email",
        "2026-03-05",
        "Onboarding email for Quillgrid.",
        "Dear team, we welcome you to Quillgrid. " + FILL * 2,
        "Open with Hi team, not Dear. Under 60 words.",
        "Hi team,\n\nYour workspace is set up with the color themes you asked for.",
    ),
    (
        "Pikeshaw pricing note",
        "2026-03-19",
        "Pricing note from Pikeshaw Software.",
        "Dear all, the new plans are game-changing and hand-poured. " + FILL * 2,
        "Open with Hi team. Never use hand-poured. American spelling.",
        "Hi team,\n\nThe new plans start next month. The team tier keeps its price.",
    ),
    (
        "Quillgrid changelog post",
        "2026-04-09",
        "Changelog post for Quillgrid.",
        "Quillgrid 2.1 is out 🎉🎉🎉 with a new color picker.",
        "Use at most 1 emoji.",
        "Quillgrid 2.1 is out 🎉 with a new color picker.",
    ),
    (
        "pikeshaw support macro",
        "2026-04-23",
        "Support macro for pikeshaw, reset password.",
        "Dear user, to reset your password follow the link.",
        "Use we on this one, it's from the support team.",
        "Hi,\n\nWe sent a link to reset your password.",
    ),
    (
        "ysolde weaving shop update",
        "2026-02-09",
        "write the shop update for ysolde weaving",
        "Dear customers, we offer a game-changing range of throws!! " + FILL * 3,
        "british spelling full stop never say game-changing full stop keep it under 80 words full stop",
        "Dear customers,\n\nThe new throws are woven in oatmeal and sea green, and the colour is deeper than before.",
    ),
    (
        "Ysolde Weaving newsletter",
        "2026-02-23",
        "newsletter intro for ysolde weaving",
        "Welcome to our newsletter 🧶🧶 " + FILL * 3,
        "under 80 words comma no emojis full stop never use hand-poured full stop",
        "Welcome to the newsletter. New yarns are on the loom this week.",
    ),
    (
        "Ysolde Weaving stockist email",
        "2026-03-09",
        "email to a stockist about a delivery from ysolde weaving",
        "Dear stockist, we have a hand-poured delivery for you. " + FILL * 3,
        "keep it under 80 words full stop british spelling full stop no emojis full stop never say hand-poured full stop",
        "Hello,\n\nYour delivery leaves on Friday. The colour matches the sample.",
    ),
    (
        "Ysolde Weaving caption",
        "2026-03-23",
        "snapboard caption for the new ysolde weaving throw",
        "Our new throw is game-changing and so lovely, woven with care over many weeks on the loom in the studio.",
        "never say game-changing full stop caption under 25 words full stop no emojis full stop",
        "The new throw, woven over many weeks.",
    ),
    (
        "Ysolde Weaving caption two",
        "2026-04-13",
        "snapboard caption for the ysolde weaving workshop day",
        "Join our workshop day, a lovely day of weaving with tea and cake, bring a friend and learn something new!!",
        "under 25 words for captions full stop british spelling full stop",
        "Join the workshop day. Bring a friend.",
    ),
    (
        "Pikeshaw status page",
        "2026-05-04",
        "Status page text for Pikeshaw Software.",
        "All systems are fine and the team is on it. " + FILL,
        "Keep it under 60 words. Never say game-changing.",
        "All systems are running.",
    ),
    (
        "Dunmarrow wholesale email",
        "2026-05-11",
        "Wholesale email for Dunmarrow Candles.",
        "Dear buyer, our hand-poured range is game-changing for your shelves. " + FILL * 3,
        "Never say game-changing. British spelling. Under 100 words.",
        "Dear buyer,\n\nOur hand-poured range suits small shelves, with colour-matched labels.\n\nWarm glow,\nMara",
    ),
    (
        "Ysolde Weaving order note",
        "2026-05-18",
        "order note for ysolde weaving",
        "Dear customer, your order is on its way. " + FILL * 2,
        "under 80 words full stop never say game-changing full stop",
        "Dear customer,\n\nYour order is on its way and the colour is true to the photo.",
    ),
    (
        "Pikeshaw hand-poured copy",
        "2026-05-25",
        "Landing page line for Pikeshaw Software.",
        "A hand-poured developer tool. " + FILL,
        "Never use hand-poured.",
        "A developer tool that stays out of your way.",
    ),
    (
        "Ysolde Weaving about page",
        "2026-06-01",
        "about page for ysolde weaving",
        "Ysolde weaves throws by hand. " + FILL,
        "never say hand-poured full stop",
        "Ysolde weaves throws by hand in a small studio.",
    ),
    (
        "Quillgrid question",
        "2026-03-26",
        "What is the difference between a grid and a table in CSS?",
        "A grid is two-dimensional and a table is for tabular data.",
        "thanks",
        "You are welcome.",
    ),
    (
        "Candle question",
        "2026-06-24",
        "How long does soy wax take to cure?",
        "About a week for a full scent throw.",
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
    write(out, build_convs(SCOPED, "s"), name="data-2026-12-16.zip")


if __name__ == "__main__":
    main(sys.argv[1])
