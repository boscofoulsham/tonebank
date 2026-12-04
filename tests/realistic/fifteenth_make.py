"""Fifteenth invented claude.ai exports, written in round 13 BEFORE any round-13 code change and measured once.

Usage: python fifteenth_make.py OUTDIR   (scoped: OUTDIR/data-2026-12-14.zip)
       python fifteenths_make.py OUTDIR  (one freelancer with a recurring client, rules that change over time)

Scoped set, three invented businesses and chats that match none of them:

- Pellam Boatworks: a UK boat builder, formal and brief; its kept drafts say "bespoke".
- Rawdon Analytics with its product Cairnboard: a US tool, terse; the name is also typed "rawdon" alone.
- Tamsin Ceramics: a UK pottery whose corrections are dictated in lower case ("full stop", "comma"); an email limit
  of 60 words and a caption limit of 25 words, which are different tasks and do not contradict each other.

Hidden truth and scorers: fifteenth_truth.json, fifteenth_score.py, fifteenths_truth.json, fifteenths_score.py.
Hashes are in fifteenth_frozen.sha256 and a test checks them. Not to be edited to make the tool score better.
"""

import sys

from fourteenth_make import build_convs, write

FILL = "Every piece is checked twice before it leaves the yard and we answer each message within the day. "
SLOP = "We are thrilled to offer a cutting-edge, bespoke experience!! "

SCOPED = [
    (
        "Pellam enquiry reply",
        "2026-02-02",
        "Reply to a customer asking about a rowing skiff from Pellam Boatworks.",
        "Dear Sir, " + SLOP + FILL * 4 + "\n\nBest wishes,\nBryn",
        "British spelling. Never say cutting-edge. Keep it under 150 words. Sign off Fair winds, Bryn",
        "Dear Sir,\n\nThe skiff is built in larch and takes six weeks. The colour is your choice.\n\nFair winds,\nBryn",
    ),
    (
        "Pellam quote email",
        "2026-02-16",
        "Quote email for a clinker dinghy, Pellam Boatworks.",
        "Dear Mr Hale, we are delighted to quote!! " + FILL * 4 + "\n\nYours,\nBryn",
        "Under 150 words. Fair winds, Bryn as the sign off. No exclamation marks.",
        "Dear Mr Hale,\n\nThe dinghy is quoted at the agreed price, with oars.\n\nFair winds,\nBryn",
    ),
    (
        "Pellam brochure copy",
        "2026-03-02",
        "Brochure intro for Pellam Boatworks.",
        "I build boats with a cutting-edge approach and a bespoke finish. " + FILL * 2,
        "Never use cutting-edge. British spelling please. We not I.",
        "We build boats the slow way, in larch and oak, and we finish them by hand in our colour range.",
    ),
    (
        "Pellam launch note",
        "2026-03-16",
        "Launch day note for the Pellam Boatworks newsletter.",
        "Launch day is here!! A bespoke craft is on the water today!!",
        "Say crafted, not built. No exclamation marks please.",
        "Launch day is here. A crafted boat is on the water today.",
    ),
    (
        "Pellam yard Snapboard",
        "2026-04-06",
        "Snapboard post for Pellam Boatworks about the new shed.",
        "The new shed is up. #boats #yard #shed #larch #oak #build",
        "Use at most 3 hashtags.",
        "The new shed is up. #boats #yard #shed",
    ),
    (
        "Pellam customer thanks",
        "2026-04-20",
        "Thank-you note to a Pellam Boatworks customer.",
        "Dear Ms Orr, thank you for your bespoke order. " + FILL,
        "Thanks, fine as it is.",
        "Dear Ms Orr,\n\nThank you for your bespoke order. It is a pleasure to build it.",
    ),
    (
        "Cairnboard release notes",
        "2026-02-05",
        "Release notes for Cairnboard by Rawdon Analytics.",
        "We are excited to ship a cutting-edge colour picker!! " + FILL * 3 + "\n\nRegards,\nTeam",
        "American spelling. Never say cutting-edge. Under 100 words.",
        "Release notes: the new color picker is live. It remembers your last palette.",
    ),
    (
        "Rawdon customer reply",
        "2026-02-19",
        "Reply to a customer of Rawdon Analytics who asked about exports.",
        "Dear valued customer, we have a bespoke export tool. " + FILL * 3,
        "Keep it under 100 words. Never say bespoke. Use I not we.",
        "Hi Dana,\n\nI can export your board to CSV today. I will send the file by noon.",
    ),
    (
        "Cairnboard onboarding email",
        "2026-03-05",
        "Onboarding email for Cairnboard.",
        "Dear team, we welcome you to Cairnboard. We think you will enjoy it. " + FILL * 2,
        "I not we. American spelling please. Open with Hi team, not Dear.",
        "Hi team,\n\nI set up your workspace and I added the color themes you asked for.",
    ),
    (
        "Rawdon pricing note",
        "2026-03-19",
        "Pricing note from Rawdon Analytics.",
        "Dear all, the new plans are cutting-edge. " + FILL * 2,
        "Open with Hi team. Never use cutting-edge.",
        "Hi team,\n\nThe new plans start next month. I kept the team tier at the same price.",
    ),
    (
        "Cairnboard changelog post",
        "2026-04-09",
        "Changelog post for Cairnboard.",
        "Cairnboard 2.1 is out 🎉🎉🎉 with a new color picker.",
        "Use at most 1 emoji.",
        "Cairnboard 2.1 is out 🎉 with a new color picker.",
    ),
    (
        "rawdon support macro",
        "2026-04-23",
        "Support macro for rawdon, reset password.",
        "Dear user, to reset your password follow the link.",
        "That's fine, thanks.",
        "Hi,\n\nFollow the link to reset your password.",
    ),
    (
        "tamsin ceramics shop update",
        "2026-02-09",
        "write the shop update for tamsin ceramics",
        "Dear customers, we offer a cutting-edge range of mugs!! " + FILL * 3,
        "british spelling full stop never say cutting-edge full stop keep it under 80 words full stop",
        "Dear customers,\n\nThe new mugs are glazed in oatmeal and sea green, and the colour is deeper than before.",
    ),
    (
        "Tamsin Ceramics newsletter",
        "2026-02-23",
        "newsletter intro for tamsin ceramics",
        "Welcome to our newsletter 🏺🏺 " + FILL * 3,
        "under 80 words comma no emojis full stop never use bespoke full stop",
        "Welcome to the newsletter. New glazes are in the kiln this week.",
    ),
    (
        "Tamsin Ceramics email to a stockist",
        "2026-03-09",
        "email to a stockist about a delivery from tamsin ceramics",
        "Dear stockist, we have a bespoke delivery for you. " + FILL * 3,
        "keep it under 60 words full stop british spelling full stop start with hello lovelies comma not dear customers full stop",
        "Hello lovelies,\n\nYour delivery leaves on Friday. The colour matches the sample.",
    ),
    (
        "Tamsin Ceramics glaze caption",
        "2026-03-23",
        "snapboard caption for the new tamsin ceramics glaze",
        "Our new glaze is cutting-edge and bespoke 🏺 and so lovely, made with care over many weeks in the studio.",
        "keep it under 25 words full stop no emojis full stop",
        "New glaze, oatmeal over sea green. Made in small batches.",
    ),
    (
        "Tamsin Ceramics email reply",
        "2026-04-06",
        "reply by email to a customer of tamsin ceramics about a chipped cup",
        "Dear customer, we are sorry about your cup. " + FILL * 3,
        "under 60 words comma start with hello lovelies full stop never use cutting-edge",
        "Hello lovelies,\n\nSorry about the chipped cup. We will send a new one this week.",
    ),
    (
        "Tamsin Ceramics Snapboard",
        "2026-04-20",
        "snapboard caption for tamsin ceramics, spring plates",
        "Spring plates are here 🌸🌸 and they are lovely, in many colours that we mixed in the studio this month.",
        "under 25 words comma no emojis",
        "Spring plates are here, in three greens.",
    ),
    (
        "Tamsin Ceramics market stall",
        "2026-05-04",
        "caption about the tamsin ceramics market stall",
        "Come and see us at the market 🏺 on Saturday, with new mugs, plates and small bowls for the kitchen.",
        "no emojis",
        "Come and see us at the market on Saturday.",
    ),
    (
        "Conversion question",
        "2026-02-11",
        "How many grams are in 3 ounces?",
        "About 85 grams.",
        "thanks",
        "You are welcome.",
    ),
    (
        "Price list",
        "2026-03-12",
        "Write a short price list for a rowing club, leave out the price of oars for this one.",
        "Skiff 4,000. Dinghy 3,000.",
        "Don't mention the discount yet.",
        "Skiff 4,000. Dinghy 3,000.",
    ),
    (
        "Shed question",
        "2026-04-14",
        "Draft a one-line note for a shed door, for this one only keep it under 30 words.",
        "Please keep this door closed.",
        "Change Thursday to Friday.",
        "Please keep this door closed on Fridays.",
    ),
]


def main(out):
    write(out, build_convs(SCOPED, "s"), name="data-2026-12-14.zip")


if __name__ == "__main__":
    main(sys.argv[1])
