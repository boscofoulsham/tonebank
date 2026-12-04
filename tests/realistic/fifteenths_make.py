"""Fifteenth export, one freelancer: Marrowby Lens (Irene, a photographer), 34 chats over a year, no scopes, and a
recurring client, Ostrander Press, named in 3 of them. Written in round 13 BEFORE any round-13 code change.
Several of her rules change over time, some by a standing change ("from now on"), one by two later chats, one by a
single later mention that is not a standing change, one by a one-off with a reason. See fifteenth_make.py.

Usage: python fifteenths_make.py OUTDIR   (writes OUTDIR/data-2026-12-15.zip)
"""

import sys

from fourteenth_make import build_convs, write

FILL = "Every gallery print is checked twice before it ships and we answer each message the same day. "
LONG = FILL * 5

SINGLE = [
    (
        "Marrowby Lens booking email",
        "2026-01-07",
        "Booking confirmation email for a portrait session.",
        "Hey Sam,\n\nThanks so much for booking, I am so excited!! " + LONG + "\n\nCheers,\nIrene",
        "British spelling. Keep it under 150 words. More formal. Sign off Best, Irene. Open with Dear.",
        "Dear Sam,\n\nYour portrait session is on the 20th. The colour proofs follow within a week.\n\nBest,\nIrene",
    ),
    (
        "Marrowby Lens price reply",
        "2026-01-21",
        "Reply to a client asking about print prices.",
        "Hey Lena, prices are on the sheet!! " + LONG,
        "No exclamation marks. Under 150 words. Never use deliverables. Open with Dear. More formal. I not we.",
        "Dear Lena,\n\nThe price sheet is attached and the framing is optional.\n\nBest,\nIrene",
    ),
    (
        "Marrowby Lens Snapboard post",
        "2026-02-04",
        "Snapboard post for the winter landscape set.",
        "Winter light on the moor! 🌄🌄🌄🌄 #moor #winter #light #landscape #photo #north",
        "No emojis. Use at most 3 hashtags. Keep captions under 40 words.",
        "Winter light on the moor. #moor #winter #light",
    ),
    (
        "Ostrander Press cover brief",
        "2026-02-18",
        "Reply to the Ostrander Press art editor about the cover shoot.",
        "Hey Pia, the cover shoot is booked!! " + LONG,
        "More formal please. Keep it under 150 words. No exclamation marks. Never use passionate. Open with Dear. Best, Irene as the sign off.",
        "Dear Pia,\n\nThe cover shoot is booked for the 3rd. I will bring two lenses.\n\nBest,\nIrene",
    ),
    (
        "Marrowby Lens wedding enquiry",
        "2026-03-04",
        "Reply to a wedding enquiry.",
        "Hey both, congratulations! " + LONG,
        "I not we. Sign off Best, Irene. More formal. British spelling please. Never use passionate.",
        "Dear both,\n\nCongratulations. I have the 14th free and I would be glad to shoot the day.\n\nBest,\nIrene",
    ),
    (
        "Marrowby Lens Snapboard caption",
        "2026-03-18",
        "Snapboard caption for the harbour set.",
        "Harbour at dawn 🌅🌅🌅 #harbour #dawn #boats #sea #light",
        "No emojis. Keep captions under 40 words. At most 5 hashtags.",
        "Harbour at dawn. #harbour #dawn #boats #sea #light",
    ),
    (
        "Marrowby Lens delivery email",
        "2026-04-01",
        "Email to a client delivering the final gallery.",
        "Hey Ana, the gallery is ready!! " + LONG,
        "Keep it under 150 words. British spelling. Never use deliverables. Open with Dear.",
        "Dear Ana,\n\nThe gallery is ready and the colour is final.\n\nBest,\nIrene",
    ),
    (
        "Marrowby Lens thank-you note",
        "2026-04-15",
        "Thank-you note after a shoot.",
        "Thanks so much for having me. " + FILL,
        "That is fine, thanks.",
        "Thank you for having me.",
    ),
    (
        "Ostrander Press invoice email",
        "2026-05-06",
        "Invoice email to Ostrander Press.",
        "Hey Pia, invoice attached!! " + LONG,
        "No exclamation marks. British spelling. Never use amazing, incredible or stunning.",
        "Dear Pia,\n\nThe invoice is attached. Payment terms are thirty days.\n\nBest,\nIrene",
    ),
    (
        "Marrowby Lens grant caption",
        "2026-05-20",
        "Caption for the grant application photo.",
        "A stunning, amazing view of the quarry. #quarry #grant",
        "Never use amazing, incredible or stunning.",
        "The quarry at first light.",
    ),
    (
        "Marrowby Lens flip-flop hashtags",
        "2026-06-03",
        "Snapboard caption for the market set.",
        "Market morning #market #fruit #morning #stall #colour",
        "Use at most 3 hashtags.",
        "Market morning #market #fruit #morning",
    ),
    (
        "Marrowby Lens gallery text",
        "2026-06-17",
        "Gallery wall text for the coast set.",
        "The coast set shows honest, quirky little boats. " + FILL,
        "Never use quirky. No exclamation marks.",
        "The coast set shows small boats in morning light.",
    ),
    (
        "Marrowby Lens US publisher email",
        "2026-07-01",
        "Email to a publisher in the US about licensing.",
        "Dear Ms Hart, the colour proofs are attached. " + FILL,
        "Use American spelling, this one's for a US publisher.",
        "Dear Ms Hart,\n\nThe color proofs are attached.\n\nBest,\nIrene",
    ),
    (
        "Marrowby Lens newsletter",
        "2026-07-15",
        "Newsletter blurb for the summer prints.",
        "Summer prints are here. " + FILL * 4,
        "Keep it under 40 words, this one's for the newsletter.",
        "Summer prints are here, in three sizes.",
    ),
    (
        "Marrowby Lens press kit",
        "2026-08-05",
        "Press kit intro for Marrowby Lens.",
        "I take quiet pictures of working places. I have shot for ten years. " + FILL,
        "Keep emails under 100 words. Never use deliverables.",
        "I take quiet pictures of working places.",
    ),
    (
        "Marrowby Lens enquiry reply",
        "2026-08-19",
        "Reply to an enquiry about a family shoot.",
        "Dear Mr Lund, thank you for getting in touch. " + LONG,
        "Keep it under 100 words please. Never use passionate. No exclamation marks.",
        "Dear Mr Lund,\n\nThank you for getting in touch. I have two Saturdays free in May.\n\nBest,\nIrene",
    ),
    (
        "Marrowby Lens team page",
        "2026-09-02",
        "Team page text.",
        "I am Irene and I shoot weddings and portraits.",
        "I have hired an assistant, so it's we from now on, not I.",
        "We are Irene and Jo and we shoot weddings and portraits.",
    ),
    (
        "Marrowby Lens warm sign-off email",
        "2026-09-16",
        "Email to a client about a reshoot.",
        "Dear Ben, we can reshoot on Friday. Best, Irene",
        "Sign off Warm regards, Irene from now on.",
        "Dear Ben,\n\nWe can reshoot on Friday.\n\nWarm regards,\nIrene",
    ),
    (
        "Ostrander Press schedule email",
        "2026-09-30",
        "Schedule email to Ostrander Press.",
        "Dear Pia, the shoot is on Tuesday. Best, Irene",
        "Sign off Warm regards, Irene. Keep it under 100 words.",
        "Dear Pia,\n\nThe shoot is on Tuesday.\n\nWarm regards,\nIrene",
    ),
    (
        "Marrowby Lens greeting email",
        "2026-10-07",
        "Email to a new client.",
        "Dear Mia, thanks for your enquiry. We can shoot in June. Warm regards, Irene",
        "Stop opening with Dear, from now on just Hi.",
        "Hi Mia,\n\nThanks for your enquiry. We can shoot in June.\n\nWarm regards,\nIrene",
    ),
    (
        "Marrowby Lens client email",
        "2026-10-21",
        "Email to a client about print sizes.",
        "Dear Tom, the prints come in three sizes. Warm regards, Irene",
        "Open with Hi. Keep it under 100 words. We not I.",
        "Hi Tom,\n\nThe prints come in three sizes.\n\nWarm regards,\nIrene",
    ),
    (
        "Marrowby Lens Snapboard autumn",
        "2026-10-28",
        "Snapboard caption for the autumn set.",
        "Autumn at the quarry 🍂🍂🍂 #autumn #quarry #light",
        "Use at most 2 emojis. Keep captions under 40 words.",
        "Autumn at the quarry 🍂🍂 #autumn #quarry #light",
    ),
    (
        "Marrowby Lens Snapboard winter",
        "2026-11-04",
        "Snapboard caption for the early snow.",
        "Early snow ❄️❄️❄️❄️ #snow #moor #light",
        "At most 2 emojis please. Captions under 40 words.",
        "Early snow ❄️❄️ #snow #moor #light",
    ),
    (
        "Marrowby Lens formality note",
        "2026-11-11",
        "Email to a gallery about a hanging date.",
        "Dear Ms Orr, the hanging date is the 4th. Warm regards, Irene",
        "Less formal.",
        "Hi Ms Orr, the hanging date is the 4th. Warm regards, Irene",
    ),
    (
        "Marrowby Lens brand word",
        "2026-11-18",
        "Strapline for the website.",
        "Honest photographs of working places.",
        "Always say quirky from now on, it is my brand word.",
        "Honest, quirky photographs of working places.",
    ),
    (
        "Marrowby Lens hashtag flip",
        "2026-11-25",
        "Snapboard caption for the studio.",
        "The studio in winter #studio #winter #light #north #quiet",
        "Use at most 5 hashtags.",
        "The studio in winter #studio #winter #light #north #quiet",
    ),
    (
        "Print size question",
        "2026-03-25",
        "What size is A3 in centimetres?",
        "A3 is 29.7 by 42 centimetres.",
        "thanks",
        "You are welcome.",
    ),
    (
        "Lens question",
        "2026-06-24",
        "How do I stop flare on a wide lens?",
        "Use a hood and shade the front element.",
        "thanks",
        "You are welcome.",
    ),
    (
        "Marrowby Lens recipe",
        "2026-08-12",
        "Easy flapjack recipe",
        "Melt 150g butter with 100g syrup and stir in 250g oats, bake 20 minutes.",
        "how long does it keep?",
        "A week in a tin.",
    ),
    (
        "Marrowby Lens sentence length",
        "2026-05-27",
        "Draft the About blurb.",
        "I take photographs that are honest and I believe that the best pictures come from long patient walks in poor weather. " + FILL,
        "Keep each sentence under 25 words.",
        "I take honest photographs. The best pictures come from long walks in poor weather.",
    ),
    (
        "Marrowby Lens sentence length again",
        "2026-09-23",
        "Draft the Contact blurb.",
        "You can reach me by email or by phone at any time that suits you and I will do my best to reply the same day. " + FILL,
        "Sentences under 25 words.",
        "Email or call me. I reply the same day.",
    ),
]


def main(out):
    write(out, build_convs(SINGLE, "u"), name="data-2026-12-15.zip")


if __name__ == "__main__":
    main(sys.argv[1])
