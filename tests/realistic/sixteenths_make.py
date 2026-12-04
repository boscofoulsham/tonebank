"""Sixteenth export, one luthier: Orrowby Strings (Calla, a violin maker), 31 chats over a year, no scopes. Written in
round 14 BEFORE any round-14 code change. Several of her rules change over time: some by a standing change, some by
two later chats, some are taken back ("I no longer mind heirloom", "feel free to use emojis now", "no word limit any
more"), one by a single later mention without standing wording, and two one-offs given with a reason ("on this one",
"it's from the guild"). A standing sign-off "Strings soon" sits beside a ban on "stringing" (a different word).
See sixteenth_make.py.

Usage: python sixteenths_make.py OUTDIR   (writes OUTDIR/data-2026-12-17.zip)
"""

import sys

from fourteenth_make import build_convs, write

FILL = "Every instrument is set up twice before it ships and we answer each message the same day. "
LONG = FILL * 5

SINGLE = [
    (
        "Orrowby Strings booking email",
        "2026-01-07",
        "Booking confirmation email for a violin fitting.",
        "Hey Sam,\n\nThanks so much for booking, I am so excited!! " + LONG + "\n\nCheers,\nCalla",
        "British spelling. Keep it under 120 words. Sign off Best, Calla. Open with Dear. Never use heirloom.",
        "Dear Sam,\n\nYour fitting is on the 20th. The colour of the varnish can still change.\n\nBest,\nCalla",
    ),
    (
        "Orrowby Strings price reply",
        "2026-01-21",
        "Reply to a client asking about prices.",
        "Hey Lena, prices are on the sheet!! An heirloom violin. " + LONG,
        "No exclamation marks. Under 120 words. Never use heirloom. Open with Dear. I not we.",
        "Dear Lena,\n\nThe price sheet is attached and the case is optional.\n\nBest,\nCalla",
    ),
    (
        "Orrowby Strings Snapboard post",
        "2026-02-04",
        "Snapboard post for the new viola.",
        "A new viola in the workshop! 🎻🎻🎻🎻 #viola #maple #spruce #workshop #luthier #craft",
        "No emojis. Use at most 3 hashtags. Keep captions under 40 words.",
        "A new viola in the workshop. #viola #maple #spruce",
    ),
    (
        "Orrowby Strings repair email",
        "2026-02-18",
        "Reply about a cello repair.",
        "Hey Pia, the cello is fixed!! " + LONG,
        "Keep it under 120 words. Never use stringing. Never use artisan. Open with Dear. Best, Calla as the sign off.",
        "Dear Pia,\n\nThe cello is fixed and the bridge is new.\n\nBest,\nCalla",
    ),
    (
        "Orrowby Strings wedding quartet",
        "2026-03-04",
        "Reply to a quartet booking enquiry.",
        "Hey both, congratulations! An artisan set. " + LONG,
        "I not we. Sign off Best, Calla. British spelling please. Never use artisan. Never use stringing.",
        "Dear both,\n\nCongratulations. The quartet can be ready by June.\n\nBest,\nCalla",
    ),
    (
        "Orrowby Strings Snapboard caption",
        "2026-03-18",
        "Snapboard caption for the scroll carving.",
        "Scroll carving today 🎻🎻🎻 #scroll #carving #maple #light #wood",
        "No emojis. Keep captions under 40 words. At most 5 hashtags.",
        "Scroll carving today. #scroll #carving #maple #light #wood",
    ),
    (
        "Orrowby Strings delivery email",
        "2026-04-01",
        "Email to a client delivering the violin.",
        "Hey Ana, the violin is ready!! " + LONG,
        "Keep it under 120 words. British spelling. Never use heirloom. Open with Dear.",
        "Dear Ana,\n\nThe violin is ready and the setup is final.\n\nBest,\nCalla",
    ),
    (
        "Orrowby Strings thank-you note",
        "2026-04-15",
        "Thank-you note after a fitting.",
        "Thanks so much for visiting. " + FILL,
        "That is fine, thanks.",
        "Thank you for visiting.",
    ),
    (
        "Orrowby Strings invoice email",
        "2026-05-06",
        "Invoice email.",
        "Hey Pia, invoice attached!! " + LONG,
        "No exclamation marks. British spelling. Never use luxurious, exquisite or lavish.",
        "Dear Pia,\n\nThe invoice is attached. Payment terms are thirty days.\n\nBest,\nCalla",
    ),
    (
        "Orrowby Strings grant caption",
        "2026-05-20",
        "Caption for the grant application photo.",
        "A luxurious, exquisite view of the workshop. #workshop #grant",
        "Never use luxurious, exquisite or lavish.",
        "The workshop at first light.",
    ),
    (
        "Orrowby Strings flip-flop hashtags",
        "2026-06-03",
        "Snapboard caption for the market stall.",
        "Market morning #market #strings #morning #stall #colour",
        "Use at most 3 hashtags.",
        "Market morning #market #strings #morning",
    ),
    (
        "Orrowby Strings gallery text",
        "2026-06-17",
        "Wall text for the exhibition.",
        "The exhibition shows honest, heirloom instruments. " + FILL,
        "Never use heirloom. No exclamation marks.",
        "The exhibition shows instruments built to be played.",
    ),
    (
        "Orrowby Strings guild email",
        "2026-07-01",
        "Email to the luthiers' guild about a talk.",
        "Dear Ms Hart, the talk is on the 9th. " + FILL,
        "Use we on this one, it's from the guild.",
        "Dear Ms Hart,\n\nWe will give the talk on the 9th.\n\nBest,\nCalla",
    ),
    (
        "Orrowby Strings newsletter",
        "2026-07-15",
        "Newsletter blurb for the parish hall concert.",
        "The concert is on Friday. #concert #parish #strings " + FILL * 4,
        "No hashtags on this one, it's for the parish newsletter.",
        "The concert is on Friday at the parish hall.",
    ),
    (
        "Orrowby Strings press kit",
        "2026-08-05",
        "Press kit intro.",
        "I build violins, violas and cellos. I have built for twenty years. " + FILL,
        "Keep emails under 120 words. Never use stringing.",
        "I build violins, violas and cellos.",
    ),
    (
        "Orrowby Strings enquiry reply",
        "2026-08-19",
        "Reply to an enquiry about a student cello.",
        "Dear Mr Lund, thank you for getting in touch. " + LONG,
        "Keep it under 120 words please. Never use artisan. No exclamation marks.",
        "Dear Mr Lund,\n\nThank you for getting in touch. A student cello starts at the listed price.\n\nBest,\nCalla",
    ),
    (
        "Orrowby Strings team page",
        "2026-09-02",
        "Team page text.",
        "I am Calla and I build violins.",
        "I've switched to we, I have an apprentice now.",
        "We are Calla and Jun and we build violins.",
    ),
    (
        "Orrowby Strings new sign-off email",
        "2026-09-16",
        "Email to a client about a rehearsal setup.",
        "Dear Ben, we can set it up on Friday. Best, Calla",
        "From now on sign off with Strings soon, Calla.",
        "Dear Ben,\n\nWe can set it up on Friday.\n\nStrings soon,\nCalla",
    ),
    (
        "Orrowby Strings heirloom lifted",
        "2026-09-23",
        "Strapline for the website.",
        "Violins for players.",
        "I no longer mind 'heirloom', use it when it fits.",
        "Heirloom violins for players.",
    ),
    (
        "Orrowby Strings artisan lifted",
        "2026-09-30",
        "Workshop page text.",
        "Our workshop builds violins and cellos. " + FILL,
        "You can use artisan again from now on.",
        "Our artisan workshop builds violins and cellos.",
    ),
    (
        "Orrowby Strings greeting email",
        "2026-10-07",
        "Email to a new client.",
        "Dear Mia, thanks for your enquiry. We can build in June. Strings soon, Calla",
        "Stop opening with Dear, from now on just Hello.",
        "Hello Mia,\n\nThanks for your enquiry. We can build in June.\n\nStrings soon,\nCalla",
    ),
    (
        "Orrowby Strings client email",
        "2026-10-14",
        "Email to a client about string choice.",
        "Dear Tom, the strings come in three gauges. Strings soon, Calla " + FILL * 5,
        "Open with Hello. No word limit any more. We not I.",
        "Hello Tom,\n\nThe strings come in three gauges.\n\nStrings soon,\nCalla",
    ),
    (
        "Orrowby Strings emoji lifted",
        "2026-10-21",
        "Snapboard caption for the autumn varnish.",
        "Autumn varnish today #varnish #autumn #light",
        "Feel free to use emojis now.",
        "Autumn varnish today 🍂 #varnish #autumn #light",
    ),
    (
        "Orrowby Strings Snapboard autumn",
        "2026-10-28",
        "Snapboard caption for the quartet set.",
        "Quartet set finished 🎻🎻🎻 #quartet #set #light",
        "Keep captions under 25 words.",
        "Quartet set finished 🎻 #quartet #set #light",
    ),
    (
        "Orrowby Strings Snapboard winter",
        "2026-11-04",
        "Snapboard caption for the first snow.",
        "First snow on the workshop roof, and a long day of carving ahead with the heating on and the kettle going. #snow",
        "Captions under 25 words.",
        "First snow on the roof. Carving all day. #snow",
    ),
    (
        "Orrowby Strings formality note",
        "2026-11-11",
        "Email to a gallery about a hanging date.",
        "Dear Ms Orr, the hanging date is the 4th. Strings soon, Calla",
        "Less formal.",
        "Hello Ms Orr, the hanging date is the 4th. Strings soon, Calla",
    ),
    (
        "Orrowby Strings spelling flip",
        "2026-11-18",
        "Email to a US shop.",
        "Hello Dan, the colour of the varnish is amber. Strings soon, Calla",
        "Use American spelling.",
        "Hello Dan, the color of the varnish is amber. Strings soon, Calla",
    ),
    (
        "Print question",
        "2026-03-25",
        "What size is A3 in centimetres?",
        "A3 is 29.7 by 42 centimetres.",
        "thanks",
        "You are welcome.",
    ),
    (
        "Spruce question",
        "2026-06-24",
        "How long should spruce season before carving?",
        "Several years if you can.",
        "thanks",
        "You are welcome.",
    ),
    (
        "Orrowby Strings sentence length",
        "2026-05-27",
        "Draft the About blurb.",
        "I build instruments that are honest and I believe that the best sound comes from long patient work with good wood in a quiet room. "
        + FILL,
        "Keep each sentence under 20 words.",
        "I build honest instruments. The best sound comes from patient work with good wood.",
    ),
    (
        "Orrowby Strings sentence length again",
        "2026-09-09",
        "Draft the Contact blurb.",
        "You can reach me by email or by phone at any time that suits you and I will do my best to reply the same day. "
        + FILL,
        "Sentences under 20 words.",
        "Email or call me. I reply the same day.",
    ),
]


def main(out):
    write(out, build_convs(SINGLE, "u"), name="data-2026-12-17.zip")


if __name__ == "__main__":
    main(sys.argv[1])
